import random
import secrets
import os

from pypdf import PdfReader
from docx import Document
from .models import (
    Candidate,
    Job,
    Application,
    Interview,
    ActivityLog
)

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from .models import Candidate, Job, Application
from datetime import timedelta
from .parser import parse_resume
from recruiters.models import Recruiter, Job
from .parser import extract_text
from .ai import calculate_score
from .matcher import calculate_match
from django.core.mail import send_mail
from django.conf import settings
from .forms import InterviewForm
from django.db.models import Avg
from recruiters.models import Recruiter, Job
from .models import ActivityLog
from django.contrib.auth import authenticate, login
from django.http import HttpResponse
from twilio.rest import Client
from django.utils import timezone
from django.contrib.auth.hashers import make_password, check_password
from recruiters.models import Job, Company
from screening.models import Candidate, Application
from .skill_extractor import extract_skills
from .matcher import calculate_match
from career_mobility.services.evidence_extractor import extract_skill_evidence
from career_mobility.services.role_matcher import recommend_roles
from career_mobility.models import (
    Skill,
    SkillAssessment,
    CandidateSkillEvidence,
)



def admin_login(request):

    if request.method == "POST":

        username = request.POST.get("username")
        password = request.POST.get("password")

        if username == "admin" and password == "admin123":

            request.session["admin"] = True

            return redirect("admin_dashboard")

        else:

            messages.error(request, "Invalid Username or Password")

    return render(request, "admin_login.html")


# Candidate Registration
def candidate_register(request):
    if request.method == "POST":
        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        phone = request.POST.get("phone", "").strip()
        password = request.POST.get("password", "")
        if Candidate.objects.filter(email__iexact=email).exists():
            return render(request, "candidate_register.html", {"error": "Candidate already registered with this email."})
        if not full_name or not email or not phone or not password:
            return render(request, "candidate_register.html", {"error": "Please fill in all required fields."})
        Candidate.objects.create(full_name=full_name, email=email, phone=phone, password=make_password(password))
        return redirect("candidate_login")
    return render(request, "candidate_register.html")



# Candidate Login
def candidate_login(request):

    if request.method == "POST":

        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        try:

            candidate = Candidate.objects.get(
                email__iexact=email
            )

            # Check hashed password or older plain-text password
            password_correct = check_password(
                password,
                candidate.password
            )

            if not password_correct:
                password_correct = (
                    candidate.password == password
                )

            if password_correct:

                request.session["candidate_id"] = candidate.id
                request.session.save()

                return redirect("candidate_dashboard")

            else:

                return render(
                    request,
                    "candidate_login.html",
                    {
                        "error": "Incorrect password. Please enter the correct password."
                    }
                )

        except Candidate.DoesNotExist:

            return render(
                request,
                "candidate_login.html",
                {
                    "error": "Invalid email address. Please register first."
                }
            )

    return render(request, "candidate_login.html")


def candidate_logout(request):
    # Clear the entire session
    request.session.flush()

    return redirect("candidate_login")


# Candidate Dashboard




def candidate_dashboard(request):

    candidate_id = request.session.get("candidate_id")

    # Check candidate login
    if not candidate_id:
        return redirect("candidate_login")

    # Get candidate details
    candidate = get_object_or_404(Candidate, id=candidate_id)

    # Get candidate skill assessments
    skill_assessments = SkillAssessment.objects.filter(
        candidate=candidate
    ).select_related("skill").order_by("-created_at")

    # Get available jobs
    jobs = Job.objects.all().order_by("-created_at")

    # Identify selected dashboard section
    active_section = request.GET.get("section", "overview")

    # Career Mobility Engine
    mobility_recommendations = []
    learning_path = []

    try:
        mobility_recommendations = recommend_roles(
            candidate,
            limit=3
        )

        for recommendation in mobility_recommendations:

            role = recommendation["role"]

            for skill_name in recommendation["missing_skills"]:

                learning_path.append({
                    "skill": skill_name,
                    "role_title": role.title,
                    "reason": (
                        "Develop this skill to improve your "
                        "match for " + role.title
                    ),
                    "priority": "High"
                })

    except Exception as e:
        print("Career Mobility Error:", e)

    # Dashboard context
    context = {
        "candidate": candidate,
        "jobs": jobs,
        "mobility_recommendations": mobility_recommendations,
        "learning_path": learning_path[:10],
        "skill_assessments": skill_assessments,
        "active_section": active_section,
    }

    return render(
        request,
        "candidate_dashboard.html",
        context
    )






def candidate_profile(request):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(Candidate, id=candidate_id)

    if request.method == "POST":

        candidate.full_name = request.POST.get("full_name")
        candidate.email = request.POST.get("email")
        candidate.phone = request.POST.get("phone")
        candidate.date_of_birth = request.POST.get("date_of_birth") or None
        candidate.gender = request.POST.get("gender")
        candidate.address = request.POST.get("address")
        candidate.qualification = request.POST.get("qualification")
        candidate.skills = request.POST.get("skills")

        candidate.save()

        messages.success(request, "Profile updated successfully.")

        return redirect("candidate_profile")

    return render(
        request,
        "candidate_profile.html",
        {"candidate": candidate},
    )






def extract_resume_text(file):

    extension = os.path.splitext(file.name)[1].lower()

    file.seek(0)

    if extension == ".pdf":

        reader = PdfReader(file)

        text = ""

        for page in reader.pages:
            text += page.extract_text() or ""

        return text

    elif extension == ".docx":

        document = Document(file)

        text = "\n".join(
            paragraph.text
            for paragraph in document.paragraphs
        )

        return text

    else:
        raise ValueError("Only PDF and DOCX files are supported.")



# Resume Upload

# Resume Upload

# Resume Upload


def upload_resume(request):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(Candidate, id=candidate_id)

    if request.method == "POST":

        resume = request.FILES.get("resume")

        if not resume:
            messages.error(request, "Please upload your resume.")
            return render(request, "upload_resume.html")

        extension = os.path.splitext(resume.name)[1].lower()

        if extension not in [".pdf", ".docx"]:
            messages.error(
                request,
                "Please upload a PDF or DOCX resume."
            )
            return render(request, "upload_resume.html")

        try:

            # Step 1: Extract resume text
            resume_text = extract_resume_text(resume)

            if not resume_text.strip():
                messages.error(
                    request,
                    "Could not extract text from your resume."
                )
                return render(request, "upload_resume.html")

            # Step 2: Automatically extract skills
            extracted_skills = extract_skills(resume_text)

            # Step 3: Check whether skills were found
            if not extracted_skills:
                messages.warning(
                    request,
                    "No technical skills were detected in your resume."
                )
                return render(request, "upload_resume.html")

            # Step 4: Save resume and extracted skills
            resume.seek(0)

            candidate.resume = resume
            candidate.skills = ", ".join(extracted_skills)

            candidate.save(update_fields=["resume", "skills"])

            # Step 5: Save evidence for extracted skills
            for skill_name in extracted_skills:

                skill, created = Skill.objects.get_or_create(
                    name=skill_name
                )

                CandidateSkillEvidence.objects.update_or_create(
                    candidate=candidate,
                    skill=skill,
                    evidence_type="resume_claim",
                    defaults={
                        "evidence_text": (
                            "This skill was detected automatically "
                            "in the uploaded resume."
                        ),
                        "evidence_source": resume.name,
                        "verification_status": "unreviewed",
                        "confidence": 0.25,
                    }
                )

            # Step 5.1: Extract detailed evidence
            evidence_summary = extract_skill_evidence(
                candidate,
                resume_text,
                source_name=resume.name
            )

            # Step 6: Get all jobs
            jobs = Job.objects.all()

            recommendations = []

            # Step 7: Match extracted skills with job skills
            for job in jobs:

                score = calculate_match(
                    candidate.skills,
                    job.skills or ""
                )

                if score >= 40:

                    recommendations.append({
                        "job": job,
                        "score": score
                    })

            # Step 8: Sort by highest matching score
            recommendations.sort(
                key=lambda item: item["score"],
                reverse=True
            )

            # Step 9: Display recommended jobs and skills
            return render(
                request,
                "recommended_jobs.html",
                {
                    "candidate": candidate,
                    "recommendations": recommendations,
                    "extracted_skills": extracted_skills,
                    "evidence_summary": evidence_summary,
                }
            )

        except Exception as e:

            messages.error(
                request,
                f"Resume processing failed: {str(e)}"
            )

    return render(request, "upload_resume.html")






# Application History
def application_history(request):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = Candidate.objects.get(id=candidate_id)

    applications = Application.objects.filter(
        candidate=candidate
    ).select_related("job")

    return render(
        request,
        "application_history.html",
        {
            "applications": applications
        }
    )

# Recruiter Registration
def recruiter_register(request):
    companies = Company.objects.all().order_by("company_name")
    if request.method == "POST":
        company_id = request.POST.get("company")
        recruiter_name = request.POST.get("recruiter_name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        phone = request.POST.get("phone", "").strip()
        password = request.POST.get("password", "")
        if not company_id:
            return render(request, "recruiter_register.html", {"companies": companies, "error": "Please select a company."})
        try:
            company = Company.objects.get(id=company_id)
        except Company.DoesNotExist:
            return render(request, "recruiter_register.html", {"companies": companies, "error": "Invalid company selected."})
        if Recruiter.objects.filter(email__iexact=email).exists():
            return render(request, "recruiter_register.html", {"companies": companies, "error": "Email already registered."})
        Recruiter.objects.create(name=recruiter_name, email=email, phone=phone, password=make_password(password), company=company)
        return redirect("recruiter_login")
    return render(request, "recruiter_register.html", {"companies": companies})





# Recruiter Login
def recruiter_login(request):
    companies = Company.objects.all().order_by("company_name")
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        company_id = request.POST.get("company")
        if not company_id:
            return render(request, "recruiter_login.html", {"companies": companies, "error": "Please select your company."})
        company = get_object_or_404(Company, id=company_id)
        recruiter = Recruiter.objects.filter(email__iexact=email, company=company).first()
        if recruiter is None:
            return render(request, "recruiter_login.html", {"companies": companies, "error": "Invalid email, password, or company."})
        password_correct = check_password(password, recruiter.password)
        if not password_correct and recruiter.password == password:
            password_correct = True
            recruiter.password = make_password(password)
            recruiter.save(update_fields=["password"])
        if password_correct:
            request.session["recruiter_id"] = recruiter.id
            request.session["recruiter_company_id"] = recruiter.company_id
            request.session.modified = True
            return redirect("recruiter_dashboard")
        return render(request, "recruiter_login.html", {"companies": companies, "error": "Invalid email, password, or company."})
    return render(request, "recruiter_login.html", {"companies": companies})



# Recruiter Dashboard
def recruiter_dashboard(request):

    recruiter_id = request.session.get(
        "recruiter_id"
    )

    if not recruiter_id:

        return redirect(
            "recruiter_login"
        )

    recruiter = get_object_or_404(
        Recruiter.objects.select_related("company"),
        id=recruiter_id
    )

    company = recruiter.company

    # Only this recruiter's company jobs
    jobs = Job.objects.filter(
        company=company
    )

    # Only applications for this company's jobs
    applications = Application.objects.filter(
        job__company=company
    ).select_related(
        "candidate",
        "job"
    )

    context = {
        "recruiter": recruiter,
        "company": company,
        "jobs": jobs,
        "applications": applications,
    }

    return render(
        request,
        "recruiter_dashboard.html",
        context
    )




def create_job(request):
    recruiter_id = request.session.get("recruiter_id")
    if not recruiter_id:
        return redirect("recruiter_login")
    recruiter = get_object_or_404(Recruiter.objects.select_related("company"), id=recruiter_id)
    if request.method == "POST":
        Job.objects.create(recruiter=recruiter, company=recruiter.company,
                           job_title=request.POST.get("job_title", "").strip(),
                           location=request.POST.get("location", "").strip(),
                           salary=request.POST.get("salary", "").strip(),
                           skills=request.POST.get("skills", "").strip(),
                           description=request.POST.get("description", "").strip())
        return redirect("view_jobs")
    return render(request, "create_job.html")




def view_jobs(request):
    recruiter_id = request.session.get("recruiter_id")
    if not recruiter_id:
        return redirect("recruiter_login")
    recruiter = get_object_or_404(Recruiter.objects.select_related("company"), id=recruiter_id)
    jobs = Job.objects.filter(company_id=recruiter.company_id).order_by("-created_at")
    return render(request, "view_jobs.html", {"jobs": jobs, "company": recruiter.company})



# Edit Job
def edit_job(request, job_id):

    job = Job.objects.get(id=job_id)

    if request.method == "POST":

        job.job_title = request.POST.get("job_title")
        job.company = request.POST.get("company")
        job.location = request.POST.get("location")
        job.salary = request.POST.get("salary")
        job.skills = request.POST.get("skills")
        job.description = request.POST.get("description")

        job.save()

        return redirect("view_jobs")

    return render(request, "edit_job.html", {"job": job})




def delete_job(request, job_id):
    job = Job.objects.get(id=job_id)
    job.delete()
    return redirect("view_jobs")




def view_applicants(request):
    recruiter_id = request.session.get("recruiter_id")
    if not recruiter_id:
        return redirect("recruiter_login")
    recruiter = get_object_or_404(Recruiter.objects.select_related("company"), id=recruiter_id)
    applications = Application.objects.filter(job__company_id=recruiter.company_id).select_related("candidate", "job", "job__company").order_by("-applied_at")
    return render(request, "view_applicants.html", {"applications": applications, "company": recruiter.company})



def ai_screening(request):
    applications = Application.objects.all()

    for app in applications:
        # Dummy score (replace with your AI score later)
        if not hasattr(app, "match_score"):
            app.match_score = 75

        if app.match_score >= 80:
            app.ai_status = "Shortlisted"
        elif app.match_score >= 60:
            app.ai_status = "Review"
        else:
            app.ai_status = "Rejected"

    context = {
        "applications": applications,
        "total_shortlisted": sum(1 for a in applications if a.ai_status == "Shortlisted"),
        "total_rejected": sum(1 for a in applications if a.ai_status == "Rejected"),
    }

    return render(request, "ai_screening.html", context)



def search_candidates(request):
    query = request.GET.get("q")

    if query:
        candidates = Candidate.objects.filter(
            full_name__icontains=query
        )
    else:
        candidates = Candidate.objects.all()

    return render(
        request,
        "search_candidates.html",
        {
            "candidates": candidates
        }
    )

def filter_candidates(request):
    recruiter_id = request.session.get("recruiter_id")
    if not recruiter_id:
        return redirect("recruiter_login")
    recruiter = get_object_or_404(Recruiter, id=recruiter_id)
    candidates = Candidate.objects.filter(application__job__company_id=recruiter.company_id).distinct()
    skills = request.GET.get("skills", "").strip()
    qualification = request.GET.get("qualification", "").strip()
    gender = request.GET.get("gender", "").strip()
    if skills:
        candidates = candidates.filter(skills__icontains=skills)
    if qualification:
        candidates = candidates.filter(qualification__icontains=qualification)
    if gender:
        candidates = candidates.filter(gender__iexact=gender)
    return render(request, "filter_candidates.html", {"candidates": candidates, "skills": skills, "qualification": qualification, "gender": gender, "company": recruiter.company})



 # Candidate View Jobs
def candidate_jobs(request):

    jobs = Job.objects.all()

    return render(
        request,
        "candidate_jobs.html",
        {
            "jobs": jobs
        }
    )   


# Apply for Job



def apply_job(request, job_id):

    import re

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(Candidate, id=candidate_id)
    job = get_object_or_404(Job, id=job_id)

    if request.method != "POST":
        return redirect("available_jobs")

    # Prevent duplicate applications
    if Application.objects.filter(
        candidate=candidate,
        job=job
    ).exists():

        messages.warning(
            request,
            "You have already applied for this job."
        )
        return redirect("available_jobs")

    # Accept a newly uploaded resume
    resume = request.FILES.get("resume")

    if resume:
        extension = os.path.splitext(resume.name)[1].lower()

        if extension not in [".pdf", ".docx"]:
            messages.error(
                request,
                "Please upload a PDF or DOCX resume."
            )
            return redirect("available_jobs")

        candidate.resume = resume
        candidate.save(update_fields=["resume"])

    # Check saved resume
    if not candidate.resume:
        messages.error(
            request,
            "Please upload your resume before applying."
        )
        return redirect("upload_resume")

    try:
        # Extract resume text
        candidate.resume.open("rb")

        try:
            resume_text = extract_resume_text(candidate.resume)
        finally:
            candidate.resume.close()

        if not resume_text or not resume_text.strip():
            messages.error(
                request,
                "Could not extract text from your resume."
            )
            return redirect("available_jobs")

        # Extract skills from the latest resume
        extracted_skills = extract_skills(resume_text)

        if extracted_skills:
            candidate.skills = ", ".join(extracted_skills)
            candidate.save(update_fields=["skills"])

               # Advanced explainable resume matching
        from .matcher import advanced_resume_match

        screening_analysis = advanced_resume_match(
            candidate,
            job,
            resume_text
        )

        # Save overall score as an integer
        match_score = round(
            screening_analysis["overall_score"]
        )

        # Get matched and missing skills
        matched_skills = screening_analysis["matched_skills"]

        missing_skill_names = screening_analysis["missing_skills"]

        missing_skill_names = [
            job_skill_map[skill] for skill in missing_skills]

        # Use the results from the advanced explainable matcher
        matched_skills = screening_analysis["matched_skills"]
        missing_skill_names = screening_analysis["missing_skills"]

        # Convert skill text into comparable lists
        candidate_skill_list = [
            skill.strip()
            for skill in re.split(r"[,;\n|]+", candidate.skills or "")
            if skill.strip()
        ]

        job_skill_list = [
            skill.strip()
            for skill in re.split(r"[,;\n|]+", job.skills or "")
            if skill.strip()
        ]

        candidate_skill_map = {
            skill.lower(): skill for skill in candidate_skill_list
        }

        job_skill_map = {
            skill.lower(): skill for skill in job_skill_list
        }

        matched_skills = [
            candidate_skill_map[skill]
            for skill in job_skill_map
            if skill in candidate_skill_map
        ]

        missing_skills = [
            skill
            for skill in job_skill_map
            if skill not in candidate_skill_map
        ]

        missing_skill_names = [
            job_skill_map[skill] for skill in missing_skills
        ]

    except Exception as e:
        messages.error(
            request,
            f"Resume processing failed: {str(e)}"
        )
        return redirect("available_jobs")

    # Determine application recommendation
    ats_score = match_score

    if match_score >= 70:
        recommendation = "Recommended"
        status = "Shortlisted"

    elif match_score >= 60:
        recommendation = "Review"
        status = "Review"

    else:
        recommendation = "Improvement Required"
        status = "Review"

    # Save application without automatically rejecting
    application = Application.objects.create(
        candidate=candidate,
        job=job,
        status=status,
        match_score=match_score,
        ats_score=ats_score,
        recommendation=recommendation,
        screening_analysis=screening_analysis
    )

    # Skill improvement suggestions
    learning_suggestions = {
        "python": "Practise Python programming, functions, OOP and problem solving.",
        "django": "Build Django applications with models, views and REST APIs.",
        "rest api": "Learn API development, HTTP methods and Django REST Framework.",
        "git": "Practise Git commits, branches, merging and GitHub.",
        "sql": "Practise SQL joins, subqueries and database queries.",
        "mysql": "Practise database design, joins and MySQL queries.",
        "javascript": "Learn DOM manipulation, ES6 and asynchronous JavaScript.",
        "react": "Build React components and practise hooks and API integration.",
        "html": "Practise semantic HTML and accessible page structures.",
        "css": "Learn responsive design, Flexbox and CSS Grid.",
        "mongodb": "Practise MongoDB collections, queries and aggregation.",
        "machine learning": "Study model training, evaluation and practical ML projects.",
        "pandas": "Practise data cleaning and analysis using Pandas.",
        "numpy": "Practise arrays, indexing and numerical operations.",
        "power bi": "Build dashboards and practise data visualization.",
        "excel": "Practise formulas, pivot tables and data analysis.",
    }

    improvement_suggestions = []

    for skill in missing_skill_names:
        suggestion = learning_suggestions.get(
            skill.lower(),
            f"Study {skill} and build a small practical project using it."
        )

        improvement_suggestions.append({
            "skill": skill,
            "suggestion": suggestion
        })

    messages.success(
        request,
        "Your job application was submitted successfully."
    )

    return render(
        request,
        "candidate_application_analysis.html",
        {
            "candidate": candidate,
            "job": job,
            "application": application,
            "match_score": match_score,
            "matched_skills": matched_skills,
            "missing_skills": missing_skill_names,
            "improvement_suggestions": improvement_suggestions,
            "recommendation": recommendation,
            "screening_analysis": screening_analysis,
        }
    )






def send_application_email(application):

    subject = "Application Status"

    message = f"""
Hello {application.candidate.full_name},

Your application for

{application.job.job_title}

has been processed.

Status : {application.status}

Match Score : {application.match_score}%

ATS Score : {application.ats_score}%

Recommendation :

{application.recommendation}

Thank you.
"""

    send_mail(

        subject,

        message,

        settings.EMAIL_HOST_USER,

        [application.candidate.email],

        fail_silently=False

    )  


def admin_dashboard(request):

    recruiters = Recruiter.objects.count()
    candidates = Candidate.objects.count()
    jobs = Job.objects.count()
    applications = Application.objects.count()
    interviews = Interview.objects.count()

    context = {
        "recruiters": recruiters,
        "candidates": candidates,
        "jobs": jobs,
        "applications": applications,
        "interviews": interviews,
    }

    return render(request, "admin_dashboard.html", context)



# ------------------------------------------
# SCHEDULE INTERVIEW
# ------------------------------------------



def schedule_interview(request, application_id):

    application = get_object_or_404(
        Application,
        id=application_id
    )

    candidate = application.candidate

    if request.method == "POST":

        # Check whether interview is already scheduled
        if Interview.objects.filter(
            application=application
        ).exists():

            messages.warning(
                request,
                "Interview already scheduled for this candidate."
            )

            return redirect("view_applicants")

        # Get form data
        interview_date = request.POST.get("date")
        interview_time = request.POST.get("time")
        location = request.POST.get("location")
        notes = request.POST.get("notes", "")

        # Validate required fields
        if not interview_date or not interview_time or not location:

            messages.error(
                request,
                "Please fill all required interview details."
            )

            return redirect(
                "schedule_interview",
                application_id=application.id
            )

        # Save interview
        interview = Interview.objects.create(
            application=application,
            interview_date=interview_date,
            interview_time=interview_time,
            location=location,
            notes=notes
        )

        # Save activity log
        ActivityLog.objects.create(
            user="Recruiter",
            action=f"Interview scheduled for {candidate.full_name}"
        )

        # Send interview invitation email
        try:

            print("Candidate Name:", candidate.full_name)
            print("Candidate Email:", candidate.email)

            email_result = send_mail(
                subject="Interview Invitation - AI Resume Screening System",

                message=f"""
Dear {candidate.full_name},

Congratulations!

Your interview has been scheduled.

Job Title: {application.job.job_title}
Company: {application.job.company}

Interview Details:

Date: {interview.interview_date}
Time: {interview.interview_time}
Location: {interview.location}

Please arrive 15 minutes before the interview.

Best Wishes,
HR Team
AI Resume Screening System
""",

                from_email=settings.DEFAULT_FROM_EMAIL,

                recipient_list=[candidate.email],

                fail_silently=False
            )

            print("Email Sending Result:", email_result)

            if email_result == 1:

                messages.success(
                    request,
                    "Interview scheduled and invitation email sent successfully."
                )

            else:

                messages.warning(
                    request,
                    "Interview scheduled, but email was not sent."
                )

        except Exception as e:

            messages.warning(
                request,
                "Interview scheduled, but email could not be sent."
            )

            print("Email Error:", str(e))

        return redirect("view_applicants")

    return render(
        request,
        "schedule_interview.html",
        {
            "application": application
        }
    )




# ------------------------------------------
# UPDATE INTERVIEW STATUS
# ------------------------------------------

def update_interview_status(request, interview_id):

    interview = get_object_or_404(
        Interview,
        id=interview_id
    )

    if request.method == "POST":

        new_status = request.POST.get("status")

        # Validate status
        valid_statuses = [
            choice[0]
            for choice in Interview.STATUS
        ]

        if new_status in valid_statuses:

            interview.status = new_status

            interview.save(update_fields=["status"])

            messages.success(
                request,
                "Interview status updated successfully."
            )

        else:

            messages.error(
                request,
                "Invalid interview status."
            )

    return redirect("interview_list")


# ------------------------------------------
# RECRUITER INTERVIEW LIST
# ------------------------------------------

def interview_list(request):

    interviews = Interview.objects.select_related(
        "application",
        "application__candidate",
        "application__job"
    ).order_by("-interview_date", "-interview_time")

    return render(
        request,
        "interview_list.html",
        {
            "interviews": interviews
        }
    )


# ------------------------------------------
# CANDIDATE MY INTERVIEW
# ------------------------------------------

def my_interview(request):

    candidate_id = request.session.get("candidate_id")

    # Check candidate login
    if not candidate_id:

        return redirect("candidate_login")

    # Get logged-in candidate
    candidate = get_object_or_404(
        Candidate,
        id=candidate_id
    )

    # Get only this candidate's interviews
    interviews = Interview.objects.filter(
        application__candidate=candidate
    ).select_related(
        "application",
        "application__job"
    ).order_by("-interview_date", "-interview_time")

    return render(
        request,
        "my_interview.html",
        {
            "interviews": interviews
        }
    )



def manage_recruiters(request):

    recruiters = Recruiter.objects.all()

    search = request.GET.get("search")

    if search:

        recruiters = recruiters.filter(
            company_name__icontains=search
        )

    return render(
        request,
        "manage_recruiters.html",
        {
            "recruiters": recruiters
        }
    )



def delete_recruiter(request, recruiter_id):

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    recruiter.delete()

    return redirect("manage_recruiters")




def manage_candidates(request):

    candidates = Candidate.objects.all()

    search = request.GET.get("search")

    if search:

        candidates = candidates.filter(
            full_name__icontains=search
        )

    return render(
        request,
        "manage_candidates.html",
        {
            "candidates": candidates
        }
    )


def delete_candidate(request, candidate_id):
    candidate = get_object_or_404(Candidate, id=candidate_id)
    candidate.delete()
    return redirect("manage_candidates")


def manage_jobs(request):

    search = request.GET.get("search")

    jobs = Job.objects.all()

    if search:
        jobs = jobs.filter(job_title__icontains=search)

    context = {
        "jobs": jobs
    }

    return render(request, "manage_jobs.html", context)


def delete_job_admin(request, job_id):

    job = get_object_or_404(Job, id=job_id)

    job.delete()

    return redirect("manage_jobs")




def manage_applications(request):

    applications = Application.objects.select_related(
        "candidate",
        "job"
    ).order_by("-id")

    search = request.GET.get("search")

    if search:
        applications = applications.filter(
            candidate__full_name__icontains=search
        )

    return render(
        request,
        "manage_applications.html",
        {
            "applications": applications
        }
    )


def delete_application(request, application_id):

    application = get_object_or_404(
        Application,
        id=application_id
    )

    application.delete()

    return redirect("manage_applications")


def manage_interviews(request):

    interviews = Interview.objects.select_related(
        "application",
        "application__candidate",
        "application__job"
    ).order_by("-id")

    search = request.GET.get("search")

    if search:
        interviews = interviews.filter(
            application__candidate__full_name__icontains=search
        )

    return render(
        request,
        "manage_interviews.html",
        {
            "interviews": interviews
        }
    )


def delete_interview(request, interview_id):

    interview = get_object_or_404(
        Interview,
        id=interview_id
    )

    interview.delete()

    return redirect("manage_interviews")


def activity_logs(request):

    logs = ActivityLog.objects.all().order_by("-created_at")

    return render(
        request,
        "activity_logs.html",
        {
            "logs": logs
        }
    )


def system_settings(request):
    return render(request, "system_settings.html")


def admin_profile(request):

    admin = {
        "name": "System Administrator",
        "email": "admin@gmail.com",
        "phone": "9876543210",
        "designation": "HR Administrator",
    }

    return render(
        request,
        "admin_profile.html",
        {"admin": admin}
    )

def admin_logout(request):

    if "admin" in request.session:
        del request.session["admin"]

    return redirect("admin_login")


def resume_analysis(request):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = Candidate.objects.get(id=candidate_id)

    context = {
        "candidate": candidate,
        "resume_score": 92,
        "ats_score": 88,
        "recommendation": "Highly Recommended",
        "skills": candidate.skills,
    }

    return render(
        request,
        "resume_analysis.html",
        context,
    )

def available_jobs(request):
    jobs = Job.objects.all().order_by("-created_at")

    return render(
        request,
        "available_jobs.html",
        {
            "jobs": jobs
        }
    )

def candidate_forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()

        if not email:
            return render(request, "candidate_forgot_password.html", {
                "error": "Please enter your registered email address."
            })

        candidate = Candidate.objects.filter(
            email__iexact=email
        ).first()

        if not candidate:
            return render(request, "candidate_forgot_password.html", {
                "error": "No candidate account was found with this email."
            })

        # Generate a 6-digit OTP
        otp = f"{secrets.randbelow(1_000_000):06d}"

                # Store OTP and reset details in the session
        request.session["candidate_reset_id"] = candidate.id
        request.session["candidate_reset_otp_hash"] = make_password(otp)
        request.session["candidate_reset_otp_created"] = (
            timezone.now().timestamp()
        )
        request.session["candidate_reset_attempts"] = 0
        request.session["candidate_reset_verified"] = False

        # Email subject and message
        subject = "Password Reset OTP"
        message = (
            f"Hello {candidate.full_name},\n\n"
            f"Your password reset OTP is: {otp}\n\n"
            "This OTP is valid for 10 minutes. "
            "Please do not share it with anyone."
        )

        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [candidate.email],
                fail_silently=False,
            )

            messages.success(
                request,
                "OTP sent successfully. Please check your email."
            )
            return redirect("candidate_verify_otp")

        except Exception as e:
            print("EMAIL SENDING ERROR:", repr(e))

            for key in [
                "candidate_reset_id",
                "candidate_reset_otp_hash",
                "candidate_reset_otp_created",
                "candidate_reset_attempts",
                "candidate_reset_verified",
            ]:
                request.session.pop(key, None)

            return render(request, "candidate_forgot_password.html", {
                "error": "Unable to send the verification code. Please try again."
            })

    return render(request, "candidate_forgot_password.html")


def candidate_verify_otp(request):
    candidate_id = request.session.get("candidate_reset_id")
    otp_hash = request.session.get("candidate_reset_otp_hash")
    created_at = request.session.get("candidate_reset_otp_created")

    if not candidate_id or not otp_hash or not created_at:
        return redirect("candidate_forgot_password")

    # OTP expires after 10 minutes
    if timezone.now().timestamp() - float(created_at) > 600:
        for key in [
            "candidate_reset_id",
            "candidate_reset_otp_hash",
            "candidate_reset_otp_created",
            "candidate_reset_attempts",
            "candidate_reset_verified",
        ]:
            request.session.pop(key, None)

        return render(request, "candidate_verify_otp.html", {
            "error": (
                "Your verification code has expired. "
                "Please request a new one."
            )
        })

    if request.method == "POST":
        entered_otp = request.POST.get("otp", "").strip()

        if not entered_otp.isdigit() or len(entered_otp) != 6:
            return render(request, "candidate_verify_otp.html", {
                "error": "Please enter the 6-digit verification code."
            })

        attempts = request.session.get("candidate_reset_attempts", 0)

        if attempts >= 5:
            for key in [
                "candidate_reset_id",
                "candidate_reset_otp_hash",
                "candidate_reset_otp_created",
                "candidate_reset_attempts",
                "candidate_reset_verified",
            ]:
                request.session.pop(key, None)

            return render(request, "candidate_forgot_password.html", {
                "error": (
                    "Too many incorrect attempts. "
                    "Please request a new code."
                )
            })

        if check_password(entered_otp, otp_hash):
            request.session["candidate_reset_verified"] = True

            # Prevent the OTP from being reused
            request.session.pop("candidate_reset_otp_hash", None)

            return redirect("candidate_reset_password")

        request.session["candidate_reset_attempts"] = attempts + 1

        return render(request, "candidate_verify_otp.html", {
            "error": "Incorrect verification code. Please try again."
        })

    return render(request, "candidate_verify_otp.html")


def candidate_reset_password(request):
    candidate_id = request.session.get("candidate_reset_id")
    verified = request.session.get("candidate_reset_verified", False)
    created_at = request.session.get("candidate_reset_otp_created")

    if not candidate_id or not verified or not created_at:
        return redirect("candidate_forgot_password")

    # Do not allow a reset after the OTP expires
    if timezone.now().timestamp() - float(created_at) > 600:
        for key in [
            "candidate_reset_id",
            "candidate_reset_otp_hash",
            "candidate_reset_otp_created",
            "candidate_reset_attempts",
            "candidate_reset_verified",
        ]:
            request.session.pop(key, None)

        return render(request, "candidate_forgot_password.html", {
            "error": (
                "Your verification session has expired. "
                "Please request a new code."
            )
        })

    candidate = get_object_or_404(Candidate, id=candidate_id)

    if request.method == "POST":
        new_password = request.POST.get("new_password", "")
        confirm_password = request.POST.get("confirm_password", "")

        if len(new_password) < 8:
            return render(request, "candidate_reset_password.html", {
                "error": "Your password must contain at least 8 characters."
            })

        if new_password != confirm_password:
            return render(request, "candidate_reset_password.html", {
                "error": "The passwords do not match."
            })

        # Save the new password securely
        candidate.password = make_password(new_password)
        candidate.save(update_fields=["password"])

        # Clear all password-reset session data
        for key in [
            "candidate_reset_id",
            "candidate_reset_otp_hash",
            "candidate_reset_otp_created",
            "candidate_reset_attempts",
            "candidate_reset_verified",
        ]:
            request.session.pop(key, None)

        messages.success(
            request,
            "Password changed successfully. Please log in with your new password."
        )

        return redirect("candidate_login")

    return render(request, "candidate_reset_password.html")





def recruiter_forgot_password(request):

    if request.method == "POST":

        email = request.POST.get("email")
        new_password = request.POST.get("new_password")
        confirm_password = request.POST.get("confirm_password")

        if not new_password or not confirm_password:
            messages.error(request, "Please enter both password fields.")
            return render(request, "recruiter_forgot_password.html")

        if new_password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, "recruiter_forgot_password.html")

        try:
            recruiter = Recruiter.objects.get(email=email)

            recruiter.password = new_password
            recruiter.save()

            messages.success(request, "Password updated successfully.")
            return redirect("recruiter_login")

        except Recruiter.DoesNotExist:
            messages.error(request, "Recruiter email not found.")

    return render(request, "recruiter_forgot_password.html")




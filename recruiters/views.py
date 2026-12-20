import secrets
import random
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse
from django.db.models import Avg, Max, Min
from django.core.mail import send_mail

from django.contrib.auth.hashers import make_password, check_password

from screening.models import Candidate, Application
from screening.job_parser import extract_job_skills

from reportlab.pdfgen import canvas
from openpyxl import Workbook

from .models import Company, Recruiter, Job
from career_mobility.models import MockInterviewSession



# ============================================================
# RECRUITER REGISTRATION
# ============================================================

def recruiter_register(request):

    companies = Company.objects.all().order_by("company_name")

    if request.method == "POST":

        recruiter_name = request.POST.get("recruiter_name", "").strip()
        email = request.POST.get("email", "").strip().lower()
        phone = request.POST.get("phone", "").strip()
        password = request.POST.get("password", "")
        company_id = request.POST.get("company")

        # Company validation
        if not company_id:

            return render(
                request,
                "recruiter_register.html",
                {
                    "companies": companies,
                    "error": "Please select a company."
                }
            )

        try:

            company = Company.objects.get(id=company_id)

        except Company.DoesNotExist:

            return render(
                request,
                "recruiter_register.html",
                {
                    "companies": companies,
                    "error": "Invalid company selected."
                }
            )

        # Email validation
        if Recruiter.objects.filter(email=email).exists():

            return render(
                request,
                "recruiter_register.html",
                {
                    "companies": companies,
                    "error": "Email already registered."
                }
            )

        # Phone validation
        if not phone.isdigit() or len(phone) != 10:

            return render(
                request,
                "recruiter_register.html",
                {
                    "companies": companies,
                    "error": "Phone number must contain exactly 10 digits."
                }
            )

        # Password validation
        if len(password) < 6:

            return render(
                request,
                "recruiter_register.html",
                {
                    "companies": companies,
                    "error": "Password must contain at least 6 characters."
                }
            )

        # Create recruiter
        Recruiter.objects.create(
            name=recruiter_name,
            email=email,
            phone=phone,
            password=make_password(password),
            company=company
        )

        return redirect("recruiter_login")

    return render(
        request,
        "recruiter_register.html",
        {
            "companies": companies
        }
    )


# ============================================================
# RECRUITER LOGIN
# ============================================================

def recruiter_login(request):
    companies = Company.objects.all().order_by("company_name")

    if request.method == "POST":
        email = request.POST.get("email")
        password = request.POST.get("password")
        company_id = request.POST.get("company")

        if not company_id:
            return render(
                request,
                "recruiter_login.html",
                {
                    "companies": companies,
                    "error": "Please select your company."
                }
            )

        try:
            company = Company.objects.get(id=company_id)
        except Company.DoesNotExist:
            return render(
                request,
                "recruiter_login.html",
                {
                    "companies": companies,
                    "error": "Invalid company selected."
                }
            )

        recruiter = Recruiter.objects.filter(
            email=email,
            company=company
        ).first()

        if recruiter is None:
            return render(
                request,
                "recruiter_login.html",
                {
                    "companies": companies,
                    "error": "Invalid email, password, or company."
                }
            )

        # Check hashed password
        password_correct = check_password(
            password,
            recruiter.password
        )

        # Support old recruiters with plain-text passwords
        if not password_correct and recruiter.password == password:
            password_correct = True

        if password_correct:
            request.session["recruiter_id"] = recruiter.id

            return redirect("recruiter_dashboard")

        return render(
            request,
            "recruiter_login.html",
            {
                "companies": companies,
                "error": "Invalid email, password, or company."
            }
        )

    return render(
        request,
        "recruiter_login.html",
        {
            "companies": companies
        }
    )



# ============================================================
# RECRUITER FORGOT PASSWORD
# ============================================================

def recruiter_forgot_password(request):

    if request.method == "POST":

        email = request.POST.get("email", "").strip().lower()

        try:
            recruiter = Recruiter.objects.get(
                email__iexact=email
            )

        except Recruiter.DoesNotExist:

            return render(
                request,
                "recruiter_forgot_password.html",
                {
                    "error": "No recruiter account found with this email."
                }
            )

        # Generate 6-digit OTP
        code = str(
            secrets.randbelow(900000) + 100000
        )

        # Clear old reset information
        request.session.pop("reset_verified", None)

        # Store reset information
        request.session["reset_recruiter_id"] = recruiter.id
        request.session["reset_code"] = code
        request.session["reset_code_created"] = (
            timezone.now().isoformat()
        )
        request.session["reset_code_attempts"] = 0

        request.session.modified = True

        # Send OTP email
        try:

            send_mail(
                subject="Recruiter Password Reset Code",

                message=(
                    f"Your password reset verification code is: {code}\n\n"
                    "This code is valid for 10 minutes.\n\n"
                    "If you did not request a password reset, "
                    "please ignore this email."
                ),

                from_email=settings.DEFAULT_FROM_EMAIL,

                recipient_list=[email],

                fail_silently=False,
            )

        except Exception as e:

            print(
                "RECRUITER RESET EMAIL ERROR:",
                repr(e)
            )

            # Clear session if email fails
            request.session.pop(
                "reset_recruiter_id",
                None
            )
            request.session.pop(
                "reset_code",
                None
            )
            request.session.pop(
                "reset_code_created",
                None
            )
            request.session.pop(
                "reset_code_attempts",
                None
            )
            request.session.pop(
                "reset_verified",
                None
            )

            request.session.modified = True

            return render(
                request,
                "recruiter_forgot_password.html",
                {
                    "error": (
                        "Unable to send the verification code. "
                        "Please try again."
                    )
                }
            )

        # OTP email sent successfully
        return redirect(
            "recruiter_verify_reset_code"
        )

    return render(
        request,
        "recruiter_forgot_password.html"
    )





def recruiter_verify_reset_code(request):

    recruiter_id = request.session.get(
        "reset_recruiter_id"
    )

    saved_code = request.session.get(
        "reset_code"
    )

    created_time = request.session.get(
        "reset_code_created"
    )

    # No active reset request
    if not recruiter_id or not saved_code or not created_time:

        return redirect(
            "recruiter_forgot_password"
        )

    # Check recruiter exists
    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    # Check OTP expiry
    try:

        created_datetime = timezone.datetime.fromisoformat(
            created_time
        )

        if timezone.is_naive(created_datetime):

            created_datetime = timezone.make_aware(
                created_datetime
            )

    except (TypeError, ValueError):

        request.session.flush()

        return redirect(
            "recruiter_forgot_password"
        )

    # OTP valid for 10 minutes
    if timezone.now() - created_datetime > timedelta(
        minutes=10
    ):

        request.session.pop(
            "reset_recruiter_id",
            None
        )
        request.session.pop(
            "reset_code",
            None
        )
        request.session.pop(
            "reset_code_created",
            None
        )
        request.session.pop(
            "reset_code_attempts",
            None
        )
        request.session.pop(
            "reset_verified",
            None
        )

        request.session.modified = True

        return render(
            request,
            "recruiter_verify_reset_code.html",
            {
                "error": (
                    "Reset code has expired. "
                    "Please request a new code."
                )
            }
        )

    # POST = verify OTP
    if request.method == "POST":

        entered_code = request.POST.get(
            "reset_code",
            ""
        ).strip()

        attempts = request.session.get(
            "reset_code_attempts",
            0
        )

        # Maximum 5 attempts
        if attempts >= 5:

            request.session.pop(
                "reset_recruiter_id",
                None
            )
            request.session.pop(
                "reset_code",
                None
            )
            request.session.pop(
                "reset_code_created",
                None
            )
            request.session.pop(
                "reset_code_attempts",
                None
            )
            request.session.pop(
                "reset_verified",
                None
            )

            request.session.modified = True

            return render(
                request,
                "recruiter_verify_reset_code.html",
                {
                    "error": (
                        "Too many incorrect attempts. "
                        "Please request a new code."
                    )
                }
            )

        # WRONG OTP
        if entered_code != saved_code:

            request.session["reset_code_attempts"] = (
                attempts + 1
            )

            request.session.modified = True

            return render(
                request,
                "recruiter_verify_reset_code.html",
                {
                    "error": (
                        "Invalid reset code. "
                        "Please try again."
                    )
                }
            )

        # ==========================================
        # CORRECT OTP
        # ==========================================

        request.session["reset_verified"] = True

        request.session.modified = True

        return redirect(
            "recruiter_reset_password"
        )

    return render(
        request,
        "recruiter_verify_reset_code.html"
    )




def recruiter_reset_password(request):

    recruiter_id = request.session.get(
        "reset_recruiter_id"
    )

    reset_verified = request.session.get(
        "reset_verified"
    )

    # User cannot open reset page directly
    if not recruiter_id or not reset_verified:

        return redirect(
            "recruiter_forgot_password"
        )

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    if request.method == "POST":

        new_password = request.POST.get(
            "new_password",
            ""
        )

        confirm_password = request.POST.get(
            "confirm_password",
            ""
        )

        # Password length
        if len(new_password) < 6:

            return render(
                request,
                "recruiter_reset_password.html",
                {
                    "error": (
                        "Password must contain at least "
                        "6 characters."
                    )
                }
            )

        # Password confirmation
        if new_password != confirm_password:

            return render(
                request,
                "recruiter_reset_password.html",
                {
                    "error": "Passwords do not match."
                }
            )

        # Hash password
        recruiter.password = make_password(
            new_password
        )

        recruiter.save(
            update_fields=["password"]
        )

        # Clear reset session
        request.session.pop(
            "reset_recruiter_id",
            None
        )
        request.session.pop(
            "reset_code",
            None
        )
        request.session.pop(
            "reset_code_created",
            None
        )
        request.session.pop(
            "reset_code_attempts",
            None
        )
        request.session.pop(
            "reset_verified",
            None
        )

        request.session.modified = True

        # Go to recruiter login
        return redirect(
            "recruiter_login"
        )

    return render(
        request,
        "recruiter_reset_password.html"
    )



# ============================================================
# RECRUITER DASHBOARD
# ============================================================

def recruiter_dashboard(request):

    recruiter_id = request.session.get("recruiter_id")

    if not recruiter_id:
        return redirect("recruiter_login")

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    # ONLY THIS COMPANY
    jobs = Job.objects.filter(
        company_id=recruiter.company_id
    )

    applications = Application.objects.filter(
        job__company_id=recruiter.company_id
    )

        # Mock interviews of candidates who applied
    # to this company's jobs only.
    mock_interviews = MockInterviewSession.objects.filter(
        candidate__application__job__company_id=recruiter.company_id
    ).select_related(
        "candidate"
    ).prefetch_related(
        "questions__answer"
    ).distinct().order_by("-created_at")

    total_jobs = jobs.count()

    total_applications = applications.count()

    total_candidates = Candidate.objects.filter(
        application__job__company_id=recruiter.company_id
    ).distinct().count()

    # Application status counts
    shortlisted = applications.filter(
        status="Shortlisted"
    ).count()

    review = applications.filter(
        status="Review"
    ).count()

    rejected = applications.filter(
        status="Rejected"
    ).count()

    # Average ATS score
    average_score = (
        applications.aggregate(
            Avg("ats_score")
        )["ats_score__avg"] or 0
    )

    # Highest ATS score
    highest_score = (
        applications.aggregate(
            Max("ats_score")
        )["ats_score__max"] or 0
    )

    # Lowest ATS score
    lowest_score = (
        applications.aggregate(
            Min("ats_score")
        )["ats_score__min"] or 0
    )

    context = {

        "total_jobs": total_jobs,

        "total_candidates": total_candidates,

        "total_applications": total_applications,

        "shortlisted": shortlisted,

        "review": review,

        "rejected": rejected,

        "average_score": round(
            average_score,
            2
        ),

        "highest_score": highest_score,

        "lowest_score": lowest_score,

        "mock_interviews": mock_interviews,

        "company": recruiter.company,
    }

    return render(
        request,
        "recruiter_dashboard.html",
        context
    )

# ============================================================
# CREATE JOB
# ============================================================

def create_job(request):

    recruiter_id = request.session.get(
        "recruiter_id"
    )

    if not recruiter_id:

        return redirect(
            "recruiter_login"
        )

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    if request.method == "POST":

        job = Job.objects.create(

            recruiter=recruiter,

            # IMPORTANT:
            # Company comes automatically
            # from logged-in recruiter.
            company=recruiter.company,

            job_title=request.POST.get(
                "job_title"
            ),

            location=request.POST.get(
                "location"
            ),

            salary=request.POST.get(
                "salary"
            ),

            skills=request.POST.get(
                "skills"
            ),

            description=request.POST.get(
                "description"
            )
        )

        return redirect(
            "view_jobs"
        )

    return render(
        request,
        "create_job.html"
    )


# ============================================================
# VIEW JOBS
# ============================================================

def view_jobs(request):

    recruiter_id = request.session.get(
        "recruiter_id"
    )

    if not recruiter_id:

        return redirect(
            "recruiter_login"
        )

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    jobs = Job.objects.filter(
        company_id=recruiter.company_id
    ).order_by(
        "-created_at"
    )

    return render(
        request,
        "view_jobs.html",
        {
            "jobs": jobs,
            "company": recruiter.company
        }
    )


# ============================================================
# EDIT JOB
# ============================================================

def edit_job(request, job_id):

    recruiter_id = request.session.get(
        "recruiter_id"
    )

    if not recruiter_id:

        return redirect(
            "recruiter_login"
        )

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    # SECURITY:
    # Job must belong to recruiter's company
    job = get_object_or_404(
        Job,
        id=job_id,
        company_id=recruiter.company_id
    )

    if request.method == "POST":

        job.job_title = request.POST.get(
            "job_title"
        )

        job.location = request.POST.get(
            "location"
        )

        job.salary = request.POST.get(
            "salary"
        )

        job.skills = request.POST.get(
            "skills"
        )

        job.description = request.POST.get(
            "description"
        )

        job.save()

        return redirect(
            "view_jobs"
        )

    return render(
        request,
        "edit_job.html",
        {
            "job": job
        }
    )


# ============================================================
# DELETE JOB
# ============================================================

def delete_job(request, job_id):

    recruiter_id = request.session.get(
        "recruiter_id"
    )

    if not recruiter_id:

        return redirect(
            "recruiter_login"
        )

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    # SECURITY:
    # Cannot delete another company's job
    job = get_object_or_404(
        Job,
        id=job_id,
        company_id=recruiter.company_id
    )

    job.delete()

    return redirect(
        "view_jobs"
    )


# ============================================================
# VIEW APPLICANTS
# ============================================================

def view_applicants(request):

    recruiter_id = request.session.get("recruiter_id")

    if not recruiter_id:
        return redirect("recruiter_login")

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    score_filter = request.GET.get("score", "all")

    applications = Application.objects.filter(
        job__company_id=recruiter.company_id
    ).select_related(
    "candidate",
    "job",
    "job__company"
).order_by("-match_score", "-applied_at")

    # AI Resume Score Filter
    if score_filter == "80":
        applications = applications.filter(
            match_score__gte=80
        )

    elif score_filter == "70":
        applications = applications.filter(
            match_score__gte=70
        )

    elif score_filter == "60":
        applications = applications.filter(
            match_score__gte=60
        )

    # Count statuses after applying the score filter
    shortlisted = applications.filter(
        status="Shortlisted"
    ).count()

    review = applications.filter(
        status="Review"
    ).count()

    rejected = applications.filter(
        status="Rejected"
    ).count()

    return render(
        request,
        "view_applicants.html",
        {
            "applications": applications,
            "company": recruiter.company,
            "score_filter": score_filter,
            "shortlisted": shortlisted,
            "review": review,
            "rejected": rejected,
        }
    )


# ============================================================
# AI SCREENING
# ============================================================

def ai_screening(request):

    recruiter_id = request.session.get(
        "recruiter_id"
    )

    if not recruiter_id:

        return redirect(
            "recruiter_login"
        )

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    # ONLY THIS COMPANY
    applications = Application.objects.filter(
    job__company_id=recruiter.company_id
).select_related(
    "candidate",
    "job",
    "job__company"
).order_by("-match_score", "-applied_at")

    total_shortlisted = applications.filter(
        match_score__gte=80
    ).count()

    total_rejected = applications.filter(
        match_score__lt=60
    ).count()

    return render(
        request,
        "ai_screening.html",
        {
            "applications": applications,

            "total_shortlisted":
                total_shortlisted,

            "total_rejected":
                total_rejected,

            "company":
                recruiter.company,
        }
    )


# ============================================================
# SEARCH CANDIDATES
# ============================================================

def search_candidates(request):

    recruiter_id = request.session.get(
        "recruiter_id"
    )

    if not recruiter_id:

        return redirect(
            "recruiter_login"
        )

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    # Candidates who applied to this company
    candidates = Candidate.objects.filter(
        application__job__company_id=recruiter.company_id
    ).distinct()

    q = request.GET.get(
        "q",
        ""
    ).strip()

    if q:

        candidates = candidates.filter(
            full_name__icontains=q
        )

    return render(
        request,
        "search_candidates.html",
        {
            "candidates": candidates,
            "company": recruiter.company
        }
    )



# ==========================
# Filter Candidates
# ==========================

def filter_candidates(request):

    recruiter_id = request.session.get("recruiter_id")

    # Check recruiter login
    if not recruiter_id:
        return redirect("recruiter_login")

    # Get logged-in recruiter
    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    # Show candidates who applied to this recruiter's company jobs
    candidates = Candidate.objects.filter(
        application__job__company_id=recruiter.company_id
    ).distinct()

    # Get filter values from the form
    skills = request.GET.get("skills", "").strip()
    qualification = request.GET.get("qualification", "").strip()
    gender = request.GET.get("gender", "").strip()

    # Filter by skills
    if skills:
        candidates = candidates.filter(
            skills__icontains=skills
        )

    # Filter by qualification
    if qualification:
        candidates = candidates.filter(
            qualification__icontains=qualification
        )

    # Filter by gender
    if gender:
        candidates = candidates.filter(
            gender__iexact=gender
        )

    return render(
        request,
        "filter_candidates.html",
        {
            "candidates": candidates,
            "skills": skills,
            "qualification": qualification,
            "gender": gender,
            "company": recruiter.company
        }
    )


# ============================================================
# EXPORT PDF
# ============================================================

def export_pdf(request):

    recruiter_id = request.session.get(
        "recruiter_id"
    )

    if not recruiter_id:

        return redirect(
            "recruiter_login"
        )

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    applications = Application.objects.filter(
        job__company_id=recruiter.company_id
    ).select_related(
        "candidate",
        "job",
        "job__company"
    )

    response = HttpResponse(
        content_type="application/pdf"
    )

    response[
        "Content-Disposition"
    ] = (
        'attachment; '
        'filename="Applications_Report.pdf"'
    )

    p = canvas.Canvas(response)

    p.setFont(
        "Helvetica-Bold",
        18
    )

    p.drawString(
        170,
        800,
        "AI Resume Screening Report"
    )

    p.setFont(
        "Helvetica",
        12
    )

    y = 760

    for app in applications:

        p.drawString(
            30,
            y,
            f"Company : {app.job.company.company_name}"
        )

        y -= 20

        p.drawString(
            30,
            y,
            f"Candidate : {app.candidate.full_name}"
        )

        y -= 20

        p.drawString(
            30,
            y,
            f"Job : {app.job.job_title}"
        )

        y -= 20

        p.drawString(
            30,
            y,
            f"Match Score : {app.match_score}%"
        )

        y -= 20

        p.drawString(
            30,
            y,
            f"ATS Score : {app.ats_score}%"
        )

        y -= 20

        p.drawString(
            30,
            y,
            f"Recommendation : {app.recommendation}"
        )

        y -= 20

        p.drawString(
            30,
            y,
            f"Status : {app.status}"
        )

        y -= 35

        if y < 60:

            p.showPage()

            p.setFont(
                "Helvetica",
                12
            )

            y = 800

    p.save()

    return response


# ============================================================
# EXPORT EXCEL
# ============================================================

def export_excel(request):

    recruiter_id = request.session.get(
        "recruiter_id"
    )

    if not recruiter_id:

        return redirect(
            "recruiter_login"
        )

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    applications = Application.objects.filter(
        job__company_id=recruiter.company_id
    ).select_related(
        "candidate",
        "job",
        "job__company"
    )

    workbook = Workbook()

    sheet = workbook.active

    sheet.title = "Applications"

    sheet.append([
        "Company",
        "Candidate",
        "Job Title",
        "Match Score",
        "ATS Score",
        "Recommendation",
        "Status"
    ])

    for app in applications:

        sheet.append([

            app.job.company.company_name,

            app.candidate.full_name,

            app.job.job_title,

            app.match_score,

            app.ats_score,

            app.recommendation,

            app.status
        ])

    response = HttpResponse(
        content_type=(
            "application/"
            "vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

    response[
        "Content-Disposition"
    ] = (
        'attachment; '
        'filename="Applications_Report.xlsx"'
    )

    workbook.save(response)

    return response

# ============================================================
# RECRUITER MOCK INTERVIEW RESULTS
# ============================================================

def recruiter_mock_interviews(request):

    recruiter_id = request.session.get("recruiter_id")

    if not recruiter_id:
        return redirect("recruiter_login")

    recruiter = get_object_or_404(
        Recruiter,
        id=recruiter_id
    )

    mock_interviews = MockInterviewSession.objects.filter(
        candidate__application__job__company_id=recruiter.company_id
    ).select_related(
        "candidate"
    ).prefetch_related(
        "questions__answer"
    ).distinct().order_by("-created_at")

    context = {
        "company": recruiter.company,
        "mock_interviews": mock_interviews,
    }

    return render(
        request,
        "recruiter_mock_interviews.html",
        context
    )
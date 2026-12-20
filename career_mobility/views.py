
from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.db import transaction

from screening.models import Candidate
from career_mobility.models import (
    Skill,
    SkillAssessment,
    AssessmentQuestion,
    AssessmentResponse,
    CandidateSkillEvidence,
    MockInterviewSession,
    MockInterviewQuestion,
    MockInterviewAnswer,
)
from career_mobility.services.assessment_service import (
    create_skill_assessment,
    get_questions_for_skill,
)

from career_mobility.services.role_matcher import recommend_roles
from career_mobility.services.verification_service import (
    calculate_skill_verification,
)

from career_mobility.services.assessment_service import (
    create_skill_assessment,
)

from career_mobility.services.mock_interview_service import (
    create_mock_interview,
)

def mobility_dashboard(request):
    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return render(request, "career_mobility/dashboard.html", {
            "login_required": True,
            "recommendations": [],
        })

    candidate = get_object_or_404(Candidate, id=candidate_id)

    recommendations = recommend_roles(candidate, limit=5)

    learning_path = []
    seen_skills = set()

    for recommendation in recommendations[:3]:
        for skill in recommendation["missing_skills"]:
            if skill not in seen_skills:
                learning_path.append({
                    "skill": skill,
                    "role": recommendation["role"].title,
                })
                seen_skills.add(skill)

    return render(request, "career_mobility/dashboard.html", {
        "candidate": candidate,
        "recommendations": recommendations,
        "learning_path": learning_path,
        "login_required": False,
    })


def career_mobility_dashboard(request):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(Candidate, id=candidate_id)

    recommendations = recommend_roles(candidate, limit=5)

    learning_path = []

    for item in recommendations:
        for skill in item["missing_skills"]:
            learning_path.append({
                "skill": skill,
                "role_title": item["role"].title,
                "reason": "Learn this skill to improve your match for "
                          + item["role"].title,
                "priority": "High",
            })

    context = {
        "candidate": candidate,
        "recommendations": recommendations,
        "learning_path": learning_path[:10],
    }

    return render(
        request,
        "career_mobility/dashboard.html",
        context
    )


@require_http_methods(["GET", "POST"])
def start_skill_assessment(request):

    # Step 1: Check candidate login
    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(
        Candidate,
        id=candidate_id
    )

    # Step 2: Get skills extracted from candidate's resume
    resume_evidence = CandidateSkillEvidence.objects.filter(
        candidate=candidate,
        evidence_type="resume_claim",
    ).select_related("skill").order_by("skill__name")

    skills = []

    for evidence in resume_evidence:

        skill_name = evidence.skill.name

        # Show only skills available in the question bank
        if (
            get_questions_for_skill(skill_name)
            and skill_name not in skills
        ):
            skills.append(skill_name)

    # Step 3: Handle assessment form
    error_message = ""

    if request.method == "POST":

        selected_skill = request.POST.get(
            "skill", ""
        ).strip()

        difficulty = request.POST.get(
            "difficulty", ""
        ).strip().lower()

        # Validate selected skill
        if selected_skill not in skills:

            error_message = (
                "Please select a valid skill from your resume."
            )

        # Validate difficulty
        elif difficulty not in [
            "beginner",
            "intermediate",
            "advanced",
        ]:

            error_message = (
                "Please select a valid difficulty level."
            )

        # Check whether questions exist for selected difficulty
        elif not get_questions_for_skill(
            selected_skill,
            difficulty
        ):

            error_message = (
                "No questions are available for this skill "
                "at the selected difficulty level."
            )

        else:

            # Step 4: Create assessment
            assessment, message = create_skill_assessment(
                candidate,
                selected_skill,
                difficulty,
            )

            if assessment:

                return redirect(
                    "take_skill_assessment",
                    assessment_id=assessment.id,
                )

            error_message = message

    # Step 5: Display assessment selection page
    return render(
        request,
        "career_mobility/start_assessment.html",
        {
            "candidate": candidate,
            "skills": skills,
            "error_message": error_message,
        },
    )




@require_http_methods(["GET", "POST"])
def take_skill_assessment(request, assessment_id):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(Candidate, id=candidate_id)

    assessment = get_object_or_404(
        SkillAssessment,
        id=assessment_id,
        candidate=candidate,
    )

    if assessment.status in ["completed", "cancelled"]:
        return redirect(
            "assessment_result",
            assessment_id=assessment.id,
        )

    questions = assessment.questions.all()

    if not questions.exists():
        return render(
            request,
            "career_mobility/take_assessment.html",
            {
                "candidate": candidate,
                "assessment": assessment,
                "questions": questions,
                "error_message": "No questions are available.",
            },
        )

    if not assessment.started_at:
        assessment.started_at = timezone.now()
        assessment.save(update_fields=["started_at"])

    if request.method == "POST":

        answers = {}

        # First validate every answer.
        for question in questions:
            answer = request.POST.get(
                f"question_{question.id}", ""
            ).strip()

            if not answer:
                return render(
                    request,
                    "career_mobility/take_assessment.html",
                    {
                        "candidate": candidate,
                        "assessment": assessment,
                        "questions": questions,
                        "error_message": (
                            "Please answer every question before submitting."
                        ),
                    },
                )

            if (
                question.question_type == "mcq"
                and answer not in question.options
            ):
                return render(
                    request,
                    "career_mobility/take_assessment.html",
                    {
                        "candidate": candidate,
                        "assessment": assessment,
                        "questions": questions,
                        "error_message": (
                            "Please select a valid option for every question."
                        ),
                    },
                )

            answers[question.id] = answer

        # Save answers only after all answers pass validation.
        with transaction.atomic():

            for question in questions:

                answer = answers[question.id]

                if question.question_type == "mcq":

                    correct = (
                        answer.casefold()
                        == question.expected_answer.strip().casefold()
                    )

                    awarded_marks = (
                        float(question.max_marks) if correct else 0.0
                    )

                    evaluation_status = "auto_evaluated"

                    explanation = (
                        "Answer matched the expected option."
                        if correct
                        else "Answer did not match the expected option."
                    )

                else:
                    awarded_marks = None
                    evaluation_status = "manual_review"
                    explanation = (
                        "This answer requires human evaluation."
                    )

                AssessmentResponse.objects.update_or_create(
                    question=question,
                    defaults={
                        "response_text": answer,
                        "awarded_marks": awarded_marks,
                        "evaluation_status": evaluation_status,
                        "evaluation_explanation": explanation,
                        "submitted_at": timezone.now(),
                    },
                )

            responses = AssessmentResponse.objects.filter(
                question__assessment=assessment
            )

            # Complete only when every question has a submitted answer.
            if responses.count() == questions.count():

                assessment.status = "completed"
                assessment.completed_at = timezone.now()

                # Calculate a score only when every answer
                # has been automatically evaluated.
                if not responses.exclude(
                    evaluation_status="auto_evaluated"
                ).exists():

                    total_marks = sum(
                        question.max_marks for question in questions
                    )

                    awarded_marks = sum(
                        response.awarded_marks or 0
                        for response in responses
                    )

                    if total_marks > 0:
                        assessment.score = round(
                            (awarded_marks / total_marks) * 100,
                            2,
                        )

                else:
                    assessment.score = None

                assessment.save(
                    update_fields=[
                        "status",
                        "completed_at",
                        "score",
                    ]
                )

                # Update the corresponding résumé skill evidence.
                skill_evidence = CandidateSkillEvidence.objects.filter(
                    candidate=candidate,
                    skill=assessment.skill,
                    evidence_type="resume_claim",
                ).first()

                if skill_evidence:
                    calculate_skill_verification(skill_evidence)

                return redirect(
                    "assessment_result",
                    assessment_id=assessment.id,
                )

    return render(
        request,
        "career_mobility/take_assessment.html",
        {
            "candidate": candidate,
            "assessment": assessment,
            "questions": questions,
        },
    )


def assessment_result(request, assessment_id):
    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(Candidate, id=candidate_id)

    assessment = get_object_or_404(
        SkillAssessment,
        id=assessment_id,
        candidate=candidate,
    )

    responses = AssessmentResponse.objects.filter(
        question__assessment=assessment
    ).select_related("question")

    manual_review_count = responses.filter(
        evaluation_status="manual_review"
    ).count()

    return render(
        request,
        "career_mobility/assessment_result.html",
        {
            "candidate": candidate,
            "assessment": assessment,
            "responses": responses,
            "manual_review_count": manual_review_count,
        },
    )



# ---------------------------------------------------------
# AI MOCK INTERVIEW VIEWS
# ---------------------------------------------------------

@require_http_methods(["GET", "POST"])
def start_mock_interview(request):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(Candidate, id=candidate_id)

    error_message = ""

    if request.method == "POST":

        target_role = request.POST.get("target_role", "").strip()

        difficulty = request.POST.get("difficulty", "").strip().lower()

        if not target_role:
            error_message = "Please enter your target job role."

        elif difficulty not in ["beginner", "intermediate", "advanced"]:
            error_message = "Please select a valid difficulty."

        else:

            interview, message = create_mock_interview(
                candidate,
                target_role,
                difficulty,
            )

            if interview:
                return redirect(
                    "take_mock_interview",
                    interview_id=interview.id,
                )

            error_message = message

    return render(
        request,
        "career_mobility/start_mock_interview.html",
        {
            "candidate": candidate,
            "error_message": error_message,
        },
    )


@require_http_methods(["GET", "POST"])
def take_mock_interview(request, interview_id):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(Candidate, id=candidate_id)

    interview = get_object_or_404(
        MockInterviewSession,
        id=interview_id,
        candidate=candidate,
    )

    if interview.status == "completed":
        return redirect(
            "mock_interview_result",
            interview_id=interview.id,
        )

    questions = interview.questions.all()

    if not questions.exists():
        return redirect("start_mock_interview")

    if not interview.started_at:
        interview.started_at = timezone.now()
        interview.status = "in_progress"
        interview.save(update_fields=["started_at", "status"])

    if request.method == "POST":

        answers = {}

        for question in questions:

            answer = request.POST.get(
                f"question_{question.id}", ""
            ).strip()

            if not answer:
                return render(
                    request,
                    "career_mobility/take_mock_interview.html",
                    {
                        "candidate": candidate,
                        "interview": interview,
                        "questions": questions,
                        "error_message": "Please answer every question.",
                    },
                )

            answers[question.id] = answer

        with transaction.atomic():

            for question in questions:

                answer_text = answers[question.id]

                # Basic keyword-based evaluation.
                # This is not a full AI evaluation.

                keywords = question.evaluation_keywords

                answer_lower = answer_text.lower()

                matched_keywords = [
                    keyword
                    for keyword in keywords
                    if keyword.lower() in answer_lower
                ]

                if keywords:

                    score = round(
                        (len(matched_keywords) / len(keywords))
                        * question.max_marks,
                        2,
                    )

                    evaluation_status = "evaluated"

                    feedback = (
                        f"Matched {len(matched_keywords)} out of "
                        f"{len(keywords)} expected keywords. "
                        "Review the question and strengthen your explanation."
                    )

                else:

                    score = None
                    evaluation_status = "manual_review"

                    feedback = (
                        "This answer requires manual evaluation."
                    )

                MockInterviewAnswer.objects.update_or_create(
                    question=question,
                    defaults={
                        "answer_text": answer_text,
                        "awarded_marks": score,
                        "feedback": feedback,
                        "evaluation_status": evaluation_status,
                        "submitted_at": timezone.now(),
                    },
                )

            responses = MockInterviewAnswer.objects.filter(
                question__interview=interview
            )

            if responses.count() == questions.count():

                interview.status = "completed"
                interview.completed_at = timezone.now()

                if not responses.filter(
                    evaluation_status="manual_review"
                ).exists():

                    total_marks = sum(
                        question.max_marks
                        for question in questions
                    )

                    awarded_marks = sum(
                        response.awarded_marks or 0
                        for response in responses
                    )

                    if total_marks > 0:
                        interview.score = round(
                            (awarded_marks / total_marks) * 100,
                            2,
                        )

                    interview.overall_feedback = (
                        "Your answers have been evaluated using "
                        "keyword matching. Review individual feedback "
                        "to identify areas for improvement."
                    )

                else:

                    interview.score = None

                    interview.overall_feedback = (
                        "Some answers require manual review. "
                        "A final score is not available yet."
                    )

                interview.save(
                    update_fields=[
                        "status",
                        "completed_at",
                        "score",
                        "overall_feedback",
                    ]
                )

                return redirect(
                    "mock_interview_result",
                    interview_id=interview.id,
                )

    return render(
        request,
        "career_mobility/take_mock_interview.html",
        {
            "candidate": candidate,
            "interview": interview,
            "questions": questions,
        },
    )


def mock_interview_result(request, interview_id):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(Candidate, id=candidate_id)

    interview = get_object_or_404(
        MockInterviewSession,
        id=interview_id,
        candidate=candidate,
    )

    responses = MockInterviewAnswer.objects.filter(
        question__interview=interview
    ).select_related("question")

    manual_review_count = responses.filter(
        evaluation_status="manual_review"
    ).count()

    return render(
        request,
        "career_mobility/mock_interview_result.html",
        {
            "candidate": candidate,
            "interview": interview,
            "responses": responses,
            "manual_review_count": manual_review_count,
        },
    )



def resume_improvement(request):

    candidate_id = request.session.get("candidate_id")

    if not candidate_id:
        return redirect("candidate_login")

    candidate = get_object_or_404(
        Candidate,
        id=candidate_id
    )

    from recruiters.models import Job

    jobs = Job.objects.all().select_related(
        "company"
    ).order_by("-created_at")

    if not candidate.resume:
        return render(
            request,
            "career_mobility/resume_improvement.html",
            {
                "candidate": candidate,
                "jobs": jobs,
                "error": "Please upload your resume first.",
            }
        )

    try:
        from screening.parser import extract_text

        from career_mobility.services.resume_improvement_service import (
            analyze_resume,
            analyze_job_match,
        )

        resume_text = extract_text(candidate.resume.path)

        analysis = analyze_resume(resume_text)

        job_analysis = None
        selected_job = None

        if request.method == "POST":

            job_id = request.POST.get("job_id")

            if job_id:
                selected_job = get_object_or_404(
                    Job,
                    id=job_id
                )

                job_analysis = analyze_job_match(
                    resume_text,
                    selected_job
                )

        return render(
            request,
            "career_mobility/resume_improvement.html",
            {
                "candidate": candidate,
                "jobs": jobs,
                "analysis": analysis,
                "job_analysis": job_analysis,
                "selected_job": selected_job,
            }
        )

    except Exception as e:

        return render(
            request,
            "career_mobility/resume_improvement.html",
            {
                "candidate": candidate,
                "jobs": jobs,
                "error": str(e),
            }
        )

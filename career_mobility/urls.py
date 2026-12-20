
from django.urls import path
from . import views

urlpatterns = [
    path("", views.mobility_dashboard, name="mobility_dashboard"),

    path(
        "dashboard/",
        views.career_mobility_dashboard,
        name="career_mobility_dashboard"
    ),

    # Skill Assessment
    path(
        "assessment/start/",
        views.start_skill_assessment,
        name="start_skill_assessment"
    ),

    path(
        "assessment/<int:assessment_id>/",
        views.take_skill_assessment,
        name="take_skill_assessment"
    ),

    path(
        "assessment/<int:assessment_id>/result/",
        views.assessment_result,
        name="assessment_result"
    ),

    # AI Mock Interview
    path(
        "mock-interview/start/",
        views.start_mock_interview,
        name="start_mock_interview"
    ),

    path(
        "mock-interview/<int:interview_id>/",
        views.take_mock_interview,
        name="take_mock_interview"
    ),

    path(
        "mock-interview/<int:interview_id>/result/",
        views.mock_interview_result,
        name="mock_interview_result"
    ),

        # Resume Improvement Assistant
    path(
        "resume-improvement/",
        views.resume_improvement,
        name="resume_improvement"
    ),
]

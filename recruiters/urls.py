from django.urls import path
from . import views


urlpatterns = [

    # =====================================================
    # RECRUITER ACCOUNT
    # =====================================================

    path(
        "register/",
        views.recruiter_register,
        name="recruiter_register"
    ),

    path(
        "login/",
        views.recruiter_login,
        name="recruiter_login"
    ),

    # =====================================================
    # FORGOT PASSWORD
    # =====================================================

path(
    "forgot-password/",
    views.recruiter_forgot_password,
    name="recruiter_forgot_password"
),

path(
    "verify-otp/",
    views.recruiter_verify_reset_code,
    name="recruiter_verify_reset_code"
),

path(
    "reset-password/",
    views.recruiter_reset_password,
    name="recruiter_reset_password"
),

    # =====================================================
    # DASHBOARD
    # =====================================================

    path(
        "dashboard/",
        views.recruiter_dashboard,
        name="recruiter_dashboard"
    ),

    # =====================================================
    # JOBS
    # =====================================================

    path(
        "create-job/",
        views.create_job,
        name="create_job"
    ),

    path(
        "view-jobs/",
        views.view_jobs,
        name="view_jobs"
    ),

    path(
        "edit-job/<int:job_id>/",
        views.edit_job,
        name="edit_job"
    ),

    path(
        "delete-job/<int:job_id>/",
        views.delete_job,
        name="delete_job"
    ),

    # =====================================================
    # APPLICANTS
    # =====================================================

    path(
        "view-applicants/",
        views.view_applicants,
        name="view_applicants"
    ),

    # =====================================================
    # AI SCREENING
    # =====================================================

    path(
        "ai-screening/",
        views.ai_screening,
        name="ai_screening"
    ),

    # =====================================================
    # CANDIDATES
    # =====================================================

    path(
        "search-candidates/",
        views.search_candidates,
        name="search_candidates"
    ),

    path(
        "filter-candidates/",
        views.filter_candidates,
        name="filter_candidates"
    ),

    # =====================================================
    # EXISTING ALIASES
    # =====================================================

    path(
        "jobs/",
        views.view_jobs,
        name="view_jobs"
    ),

    path(
        "screening/",
        views.ai_screening,
        name="ai_screening"
    ),

    path(
        "candidates/",
        views.filter_candidates,
        name="filter_candidates"
    ),

    path(
        "applications/",
        views.view_applicants,
        name="view_applicants"
    ),

    # =====================================================
    # EXPORT
    # =====================================================

    path(
        "export-pdf/",
        views.export_pdf,
        name="export_pdf"
    ),

    path(
        "export-excel/",
        views.export_excel,
        name="export_excel"
    ),

    path("mock-interviews/",
         views.recruiter_mock_interviews,
         name="recruiter_mock_interviews"
    ),
]

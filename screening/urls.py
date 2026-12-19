from django.urls import path
from . import views


urlpatterns = [

    # =========================
    # CANDIDATE
    # =========================

    path(
        "register/",
        views.candidate_register,
        name="candidate_register"
    ),

    path(
        "login/",
        views.candidate_login,
        name="candidate_login"
    ),

    path(
        "dashboard/",
        views.candidate_dashboard,
        name="candidate_dashboard"
    ),

    path(
        "profile/",
        views.candidate_profile,
        name="candidate_profile"
    ),

    path(
    "upload-resume/",
    views.upload_resume,
    name="upload_resume"
    ),

    path(
        "application-history/",
        views.application_history,
        name="application_history"
    ),

    path(
        "logout/",
        views.candidate_logout,
        name="candidate_logout"
    ),

    path(
        "resume-analysis/",
        views.resume_analysis,
        name="resume_analysis"
    ),

    path(
        "jobs/",
        views.candidate_jobs,
        name="candidate_jobs"
    ),

    path(
        "apply-job/<int:job_id>/",
        views.apply_job,
        name="apply_job"
    ),

    path(
        "available-jobs/",
        views.available_jobs,
        name="available_jobs"
    ),

path(
    "schedule-interview/<int:application_id>/",
    views.schedule_interview,
    name="schedule_interview"
),

path(
    "update-interview-status/<int:interview_id>/",
    views.update_interview_status,
    name="update_interview_status"
),

path(
    "interview-list/",
    views.interview_list,
    name="interview_list"
),

path(
    "my-interview/",
    views.my_interview,
    name="my_interview"
),


    # =========================
    # CANDIDATE FORGOT PASSWORD
    # =========================

    path(
        "forgot-password/",
        views.candidate_forgot_password,
        name="candidate_forgot_password"
    ),

    path(
        "verify-otp/",
        views.candidate_verify_otp,
        name="candidate_verify_otp"
    ),

    path(
        "reset-password/",
        views.candidate_reset_password,
        name="candidate_reset_password"
    ),


    # =========================
    # RECRUITER
    # =========================

    path(
        "recruiter/register/",
        views.recruiter_register,
        name="recruiter_register"
    ),

    path(
        "recruiter/login/",
        views.recruiter_login,
        name="recruiter_login"
    ),

    path(
        "recruiter/dashboard/",
        views.recruiter_dashboard,
        name="recruiter_dashboard"
    ),

    path(
        "recruiter/create-job/",
        views.create_job,
        name="create_job"
    ),

    path(
        "recruiter/view-jobs/",
        views.view_jobs,
        name="view_jobs"
    ),

    path(
        "recruiter/edit-job/<int:job_id>/",
        views.edit_job,
        name="edit_job"
    ),

    path(
        "recruiter/delete-job/<int:job_id>/",
        views.delete_job,
        name="delete_job"
    ),

    path(
        "recruiter/view-applicants/",
        views.view_applicants,
        name="view_applicants"
    ),

    path(
        "recruiter/ai-screening/",
        views.ai_screening,
        name="ai_screening"
    ),

    path(
        "recruiter/search-candidates/",
        views.search_candidates,
        name="search_candidates"
    ),

    path(
        "recruiter/filter-candidates/",
        views.filter_candidates,
        name="filter_candidates"
    ),


    # =========================
    # ADMIN
    # =========================

    path(
        "admin-dashboard/",
        views.admin_dashboard,
        name="admin_dashboard"
    ),

    path(
        "admin-login/",
        views.admin_login,
        name="admin_login"
    ),

    path(
        "manage-recruiters/",
        views.manage_recruiters,
        name="manage_recruiters"
    ),

    path(
        "delete-recruiter/<int:id>/",
        views.delete_recruiter,
        name="delete_recruiter"
    ),

    path(
        "manage-candidates/",
        views.manage_candidates,
        name="manage_candidates"
    ),

    path(
        "delete-candidate/<int:id>/",
        views.delete_candidate,
        name="delete_candidate"
    ),

    path(
        "manage-jobs/",
        views.manage_jobs,
        name="manage_jobs"
    ),

    path(
        "delete-job-admin/<int:job_id>/",
        views.delete_job_admin,
        name="delete_job_admin"
    ),

    path(
        "manage-applications/",
        views.manage_applications,
        name="manage_applications"
    ),

    path(
        "delete-application/<int:application_id>/",
        views.delete_application,
        name="delete_application"
    ),

    path(
        "manage-interviews/",
        views.manage_interviews,
        name="manage_interviews"
    ),

    path(
        "delete-interview/<int:interview_id>/",
        views.delete_interview,
        name="delete_interview"
    ),

    path(
        "activity-logs/",
        views.activity_logs,
        name="activity_logs"
    ),

    path(
        "system-settings/",
        views.system_settings,
        name="system_settings"
    ),

    path(
        "admin-profile/",
        views.admin_profile,
        name="admin_profile"
    ),

    path(
        "admin-logout/",
        views.admin_logout,
        name="admin_logout"
    ),

    path(
        "update-interview/<int:interview_id>/",
        views.update_interview_status,
        name="update_interview_status"
    ),
]
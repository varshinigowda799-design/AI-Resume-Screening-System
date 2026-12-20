from django.db import models
from recruiters.models import Job
from django.core.validators import RegexValidator
from django.utils import timezone
from datetime import timedelta



phone_validator = RegexValidator(
    regex=r'^\d{10}$',
    message='Phone number must contain exactly 10 digits.'
)


class Candidate(models.Model):

    full_name = models.CharField(max_length=100)

    email = models.EmailField(unique=True)

    phone = models.CharField(
        max_length=10,
        validators=[phone_validator]
    )

    password = models.CharField(max_length=100)

    resume = models.FileField(
        upload_to="resumes/",
        null=True,
        blank=True
    )

    date_of_birth = models.DateField(
        null=True,
        blank=True
    )

    gender = models.CharField(
        max_length=10,
        blank=True
    )

    address = models.TextField(
        blank=True
    )

    qualification = models.CharField(
        max_length=100,
        blank=True
    )

    education = models.CharField(
        max_length=100
    )

    skills = models.TextField()

    ats_score = models.IntegerField(
        default=0
    )

    experience = models.IntegerField(
        default=0
    )

    def __str__(self):
        return self.full_name

class Resume(models.Model):
    name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=10)
    resume = models.FileField(upload_to="resumes/")
    extracted_text = models.TextField()
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Application(models.Model):

    candidate = models.ForeignKey(
        Candidate,
        on_delete=models.CASCADE
    )

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE
    )

    status = models.CharField(
        max_length=50,
        default="Applied"
    )

    applied_at = models.DateTimeField(
        auto_now_add=True
    )

    # Resume Match Score
    match_score = models.IntegerField(
        default=0
    )

    # ATS Score
    ats_score = models.IntegerField(
        default=0
    )

    # AI Recommendation
    recommendation = models.CharField(
        max_length=100,
        default="Not Recommended"
    )
        # Advanced AI screening analysis
    screening_analysis = models.JSONField(
        default=dict,
        blank=True
    )

    def __str__(self):
        return f"{self.candidate.full_name} - {self.job.job_title}"
    

class Interview(models.Model):

    STATUS = [

        ("Scheduled","Scheduled"),

        ("Completed","Completed"),

        ("Cancelled","Cancelled"),

    ]

    application = models.OneToOneField(
        Application,
        on_delete=models.CASCADE
    )

    interview_date = models.DateField()

    interview_time = models.TimeField()

    location = models.CharField(
        max_length=200
    )

    notes = models.TextField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS,
        default="Scheduled"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.application.candidate.full_name


class ActivityLog(models.Model):

    user = models.CharField(max_length=100)

    action = models.CharField(max_length=200)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.action}"




class Admin(models.Model):
    username = models.CharField(max_length=100, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=100)

    def __str__(self):
        return self.username
    

class PasswordResetOTP(models.Model):
    phone = models.CharField(max_length=10)
    otp = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    verified = models.BooleanField(default=False)

    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(minutes=5)

    def __str__(self):
        return f"{self.phone} - {self.otp}"
    
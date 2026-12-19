
from django.db import models
from django.core.validators import RegexValidator


phone_validator = RegexValidator(
    regex=r'^\d{10}$',
    message='Phone number must contain exactly 10 digits.'
)


class Company(models.Model):
    company_name = models.CharField(
        max_length=100,
        unique=True
    )

    def __str__(self):
        return self.company_name


class Recruiter(models.Model):
    name = models.CharField(max_length=100)

    email = models.EmailField(unique=True)

    phone = models.CharField(
        max_length=10,
        validators=[phone_validator]
    )

    password = models.CharField(max_length=255)

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="recruiters",
        null=True,
        blank=True
    )

    def __str__(self):
        return self.name


class Job(models.Model):
    recruiter = models.ForeignKey(
        Recruiter,
        on_delete=models.CASCADE,
        related_name="jobs"
    )

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="jobs",
        null=True,
        blank=True
    )

    job_title = models.CharField(max_length=200)

    location = models.CharField(max_length=100)

    salary = models.CharField(max_length=100)

    skills = models.TextField()

    description = models.TextField()

    processed_skills = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.job_title

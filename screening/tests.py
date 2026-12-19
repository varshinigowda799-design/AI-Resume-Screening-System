from django.test import TestCase
from django.urls import reverse
from screening.models import Candidate
from screening.models import Job

class LoginPageTest(TestCase):

    def test_candidate_login_page(self):
        response = self.client.get(reverse("candidate_login"))
        self.assertEqual(response.status_code, 200)

    def test_recruiter_login_page(self):
        response = self.client.get(reverse("recruiter_login"))
        self.assertEqual(response.status_code, 200)

    def test_admin_login_page(self):
        response = self.client.get(reverse("admin_login"))
        self.assertEqual(response.status_code, 200)


class CandidateModelTest(TestCase):

    def test_candidate_creation(self):

        candidate = Candidate.objects.create(

            full_name="John",

            email="john@gmail.com",

            phone="9876543210",

            password="123456"

        )

        self.assertEqual(candidate.full_name, "John")

class JobTest(TestCase):

    def test_job_creation(self):

        job = Job.objects.create(

            job_title="Python Developer",

            company="ABC Pvt Ltd",

            location="Bangalore",

            salary="60000"

        )

        self.assertEqual(job.job_title,"Python Developer")
from django.shortcuts import render, redirect
from .models import Candidate

def candidate_login(request):

    if request.method == "POST":

        email = request.POST['email']
        password = request.POST['password']

        try:
            candidate = Candidate.objects.get(
                email=email,
                password=password
            )

            return render(request, "candidate_dashboard.html")

        except Candidate.DoesNotExist:

            return render(
                request,
                "candidate_login.html",
                {"error": "Invalid Email or Password"}
            )

    return render(request, "candidate_login.html")

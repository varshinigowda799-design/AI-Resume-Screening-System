from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.candidate_register, name='candidate_register'),
    path('login/', views.candidate_login, name='candidate_login'),
]
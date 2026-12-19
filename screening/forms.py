from django import forms
from .models import Interview


class InterviewForm(forms.ModelForm):

    class Meta:
        model = Interview

        fields = [
            "interview_date",
            "interview_time",
            "location",
            "notes",
            "status",
        ]

        widgets = {
            "interview_date": forms.DateInput(
                attrs={
                    "type": "date"
                }
            ),

            "interview_time": forms.TimeInput(
                attrs={
                    "type": "time"
                }
            ),

            "location": forms.TextInput(
                attrs={
                    "placeholder": "Enter interview location"
                }
            ),

            "notes": forms.Textarea(
                attrs={
                    "placeholder": "Enter interview notes",
                    "rows": 4
                }
            ),

            "status": forms.Select()
        }
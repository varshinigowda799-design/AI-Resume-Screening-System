from django.contrib import admin
from .models import Candidate, Resume, Application, Interview, ActivityLog

admin.site.register(Candidate)
admin.site.register(Resume)
admin.site.register(Application)
admin.site.register(Interview)
admin.site.register(ActivityLog)
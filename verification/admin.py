from django.contrib import admin
from .models import Verification, VerificationLog

admin.site.register(Verification)
admin.site.register(VerificationLog)
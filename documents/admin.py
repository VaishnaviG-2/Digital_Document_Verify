from django.contrib import admin
from .models import Document, AdminActionLog

from rest_framework.permissions import BasePermission

admin.site.register(Document)

class IsAdminUserRole(BasePermission):
    def has_permission(self, request, view):
        return request.user.role == 'admin'

permission_classes = [IsAdminUserRole]




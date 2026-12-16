from django.db import models

from django.conf import settings

import hashlib

class Document(models.Model):

    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )

    CATEGORY_CHOICES = (
        ('academic', 'Academic Certificate'),
        ('government', 'Government Document'),
        ('participation', 'Participation & Achievement'),
        ('professional', 'Professional & Skill Certification'),
        ('employment', 'Employment & Experience'),
        ('other', 'Other'),
    )
    AUTH_STATUS = (
        ('pending', 'Pending'),
        ('valid', 'Valid'),
        ('suspicious', 'Suspicious'),
        ('invalid', 'Invalid'),
    )

    authenticity_status = models.CharField(
        max_length=20,
        choices=AUTH_STATUS,
        default='pending'
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    subcategory = models.CharField(max_length=100, blank=True, null=True)
    
    # New Fields for Multi-Stage Verification
    detected_category = models.CharField(max_length=50, blank=True, null=True)
    confidence_score = models.IntegerField(default=0)
    confidence_level = models.CharField(max_length=10, default='LOW')
    verification_details = models.JSONField(blank=True, null=True)
    system_decision_explanation = models.TextField(blank=True, null=True)
    
    description = models.TextField(blank=True, null=True)
    file = models.FileField(upload_to='documents/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    admin_remarks = models.TextField(blank=True, null=True)
    file_hash = models.CharField(max_length=64, blank=True, null=True)
    metadata_flag = models.BooleanField(default=False)
    metadata_report = models.JSONField(blank=True, null=True)
    qr_detected = models.BooleanField(default=False)
    qr_data = models.TextField(blank=True, null=True)
    name_mismatch = models.BooleanField(default=False)
    detected_text = models.TextField(blank=True, null=True)
    ocr_text = models.TextField(blank=True, null=True)
    def __str__(self):
        return self.title

class AdminActionLog(models.Model):
    admin = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    action = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.admin} - {self.action}"
    
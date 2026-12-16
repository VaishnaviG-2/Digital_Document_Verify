from django.db import models
import uuid
from documents.models import Document

import qrcode
from io import BytesIO
from django.core.files import File

class Verification(models.Model):

    document = models.OneToOneField(
        Document,
        on_delete=models.CASCADE,
        related_name='verification'
    )

    verification_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True
    )

    qr_code = models.ImageField(
        upload_to='qr_codes/',
        blank=True,
        null=True
    )

    is_emailed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    expiry_date = models.DateTimeField(blank=True, null=True)
    is_revoked = models.BooleanField(default=False)
    revoked_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return str(self.verification_id)

class VerificationLog(models.Model):

    verification = models.ForeignKey(
        Verification,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    

    ip_address = models.GenericIPAddressField()
    verified_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.verification.verification_id} - {self.ip_address}"

   
from django.core.mail import send_mail
from django.conf import settings


def send_document_status_email(user, document, status, remarks=None):

    subject = ""
    message = ""

    if status == "pending":
        subject = "Document Uploaded - Pending Review"
        message = f"""
Hello {user.username},

Your document "{document.title}" has been successfully uploaded.

Status: Pending Review

Our administrator will review your document soon.

Regards,
SecureVerify System
"""

    elif status == "approved":
        subject = "Document Approved"
        message = f"""
Hello {user.username},

Good news!

Your document "{document.title}" has been APPROVED.

You can now access your verification ID and QR code from your dashboard.

Regards,
SecureVerify System
"""

    elif status == "rejected":
        subject = "Document Rejected"
        message = f"""
Hello {user.username},

Your document "{document.title}" has been reviewed and unfortunately rejected.

Remarks:
{remarks}

Please review the remarks and upload a corrected document.

Regards,
SecureVerify System
"""

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False
    )
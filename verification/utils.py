from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from io import BytesIO
from django.core.mail import EmailMessage
from django.conf import settings
import os

def generate_certificate_pdf(verification):
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)

    width, height = A4
    document = verification.document
    user = document.user

    # LOGO
    logo_path = os.path.join(settings.BASE_DIR, "static/images/logo.png")
    if os.path.exists(logo_path):
        p.drawImage(logo_path, 50, height-100, width=60, height=60)

    # HEADER
    p.setFont("Helvetica-Bold", 22)
    p.drawString(140, height-70, "SecureVerify")

    p.setFont("Helvetica-Bold", 18)
    p.drawString(140, height-100, "Certificate of Authenticity")

    p.setFont("Helvetica", 12)
    p.drawString(140, height-120, "Secure Digital Document Registry")

    # USER PHOTO
    try:
        if user.profile_photo and os.path.exists(user.profile_photo.path):
            p.drawImage(user.profile_photo.path, 60, height-350, width=120, height=120)
    except:
        pass

    # QR CODE
    try:
        if verification.qr_code and os.path.exists(verification.qr_code.path):
            p.drawImage(verification.qr_code.path, 80, height-500, width=90, height=90)
    except:
        pass

    # DETAILS
    x = 260
    y = height-200

    p.setFont("Helvetica-Bold", 12)
    p.drawString(x, y, "DOCUMENT TITLE")
    p.setFont("Helvetica", 12)
    p.drawString(x, y-20, document.title)

    p.setFont("Helvetica-Bold", 12)
    p.drawString(x, y-60, "ISSUED TO")
    p.drawString(x, y-80, user.username)

    p.setFont("Helvetica-Bold", 12)
    p.drawString(x, y-120, "VERIFICATION ID")
    p.setFont("Helvetica", 10)
    p.drawString(x, y-140, str(verification.verification_id))

    p.setFont("Helvetica-Bold", 12)
    p.drawString(x, y-180, "DATE OF ISSUE")
    p.setFont("Helvetica", 12)
    p.drawString(x, y-200, verification.created_at.strftime("%B %d, %Y %H:%M"))

    # VERIFIED BADGE
    p.setFillColor(colors.green)
    p.setFont("Helvetica-Bold", 14)
    p.drawString(x, y-240, "✔ Officially Verified")

    p.setFillColor(colors.black)
    p.drawString(x, y-260, "Status: Approved & Authenticated")
    p.drawString(x, y-280, "Digitally signed by SecureVerify")

    # FOOTER
    p.setFont("Helvetica", 10)
    p.drawString(60, 120, "Important Information:")
    p.drawString(60, 100, "1. This digitally signed document is valid.")
    p.drawString(60, 80, "2. Verify using QR or ID.")

    p.showPage()
    p.save()

    buffer.seek(0)
    return buffer
def send_certificate_email(verification):

    user = verification.document.user
    from django.conf import settings
    verification_url = f"{settings.SITE_URL}/verification/{verification.verification_id}/"

    # ✅ CORRECT WAY
    pdf_buffer = generate_certificate_pdf(verification)

    subject = "🎉 Your Document is Verified - SecureVerify"

    message = f"""
Hello {user.username},

Your document "{verification.document.title}" has been APPROVED.

Verification ID: {verification.verification_id}

Verify here:
{verification_url}

Certificate attached.
"""

    email = EmailMessage(
        subject,
        message,
        settings.EMAIL_HOST_USER,
        [user.email],
    )

    # ✅ ATTACH SAME PDF
    email.attach(
        f"certificate_{verification.verification_id}.pdf",
        pdf_buffer.getvalue(),
        "application/pdf"
    )

    email.send()
    
    # Mark as emailed
    verification.is_emailed = True
    verification.save()
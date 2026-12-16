from django.shortcuts import render, get_object_or_404, redirect
from .models import Verification, VerificationLog
from uuid import UUID
from accounts.decorators import admin_required
from django.utils import timezone
from documents.models import AdminActionLog
from django_ratelimit.decorators import ratelimit
from .utils import send_certificate_email, generate_certificate_pdf
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from io import BytesIO
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from django.conf import settings
import os
#@ratelimit(key='ip', rate='10/m', block=True)
def verify_document(request, verification_id):

    verification = Verification.objects.filter(
        verification_id=verification_id
    ).first()

    if verification and not verification.is_revoked:

        # Send email if not already sent
        if not verification.is_emailed:
            send_certificate_email(verification)

        # LOG ENTRY
        VerificationLog.objects.create(
            verification=verification,
            ip_address=get_client_ip(request)
        )

        return render(request, 'verification/verify_result.html', {
            'verification': verification,
            'valid': True
        })

    return render(request, 'verification/verify_result.html', {
        'valid': False
    })
def verify_search(request):
    context = {}

    if request.method == 'POST':
        verification_id = request.POST.get('verification_id')

        try:
            uuid_obj = UUID(verification_id)
            verification = Verification.objects.filter(
                verification_id=uuid_obj
            ).first()

            if verification:
                VerificationLog.objects.create(
                    verification=verification,
                    ip_address=get_client_ip(request)
                )
                return render(request, 'verification/verify_result.html', {
                    'verification': verification,
                    'valid': True
                })
            else:
                context['valid'] = False

        except:
            context['valid'] = False

    return render(request, 'verification/verify_search.html', context)

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

@admin_required
def verification_logs(request):
    logs = VerificationLog.objects.all().order_by('-verified_at')
    return render(request, 'verification/verification_logs.html', {
        'logs': logs
    })

@admin_required
def revoke_verification(request, pk):
    verification = get_object_or_404(Verification, pk=pk)
    verification.is_revoked = True
    verification.revoked_at = timezone.now()
    verification.save()

    log_admin_action(request.user, f"Revoked verification {verification.verification_id}")

    return redirect('admin_dashboard')


def log_admin_action(user, message):
    AdminActionLog.objects.create(
        admin=user,
        action=message
    )

def qr_scanner(request):
    return render(request, 'verification/qr_scanner.html')




def download_certificate(request, verification_id):

    verification = Verification.objects.get(
        verification_id=verification_id
    )

    pdf_buffer = generate_certificate_pdf(verification)

    response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="certificate_{verification_id}.pdf"'

    return response

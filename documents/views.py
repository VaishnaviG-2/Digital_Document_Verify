from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.contrib.auth import get_user_model
from django.http import FileResponse, HttpResponseForbidden, HttpResponse,JsonResponse
from io import BytesIO
from django.core.files import File
import qrcode
import hashlib
from core.email_service import send_document_status_email
from .forms import DocumentUploadForm
from .models import Document, AdminActionLog
from accounts.decorators import admin_required
from verification.models import Verification, VerificationLog
from documents.models import Document
from django.core.mail import send_mail
from verification.utils import send_certificate_email
from django.conf import settings
from .utils import generate_file_hash, extract_text_from_file, extract_keywords
from functools import wraps
from .qr_detector import scan_qr_code
from .name_validator import extract_text_from_certificate
from .certificate_detector import detect_certificate
from django.template.loader import render_to_string
from .name_matcher import compare_names

def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not request.user.is_superuser:
            return redirect('dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper

@login_required
def upload_document(request):

    if request.method == 'POST':
        form = DocumentUploadForm(request.POST, request.FILES, user=request.user)

        if form.is_valid():
            document = form.save(commit=False)
            document.user = request.user
            
            # Retrieve data from form (already validated and processed)
            ocr_text = form.cleaned_data.get('ocr_text')
            file_hash = form.cleaned_data.get('file_hash')

            document.ocr_text = ocr_text
            document.detected_text = ocr_text
            document.file_hash = file_hash
            document.name_mismatch = False # Passed form validation

            # Save once to establish file path for further processing
            document.save()

            # ---------------------------
            # Certificate Detection
            # ---------------------------
            # ---------------------------
            # 1. Category Detection
            # ---------------------------
            from .certificate_detector import detect_document_category, detect_certificate
            from .certificate_verifier import verify_certificate
            
            # Detect category and check for mismatch
            detected_cat = detect_document_category(ocr_text)
            user_cat = document.category # from form
            
            document.detected_category = detected_cat
            # We treat 'professional', 'academic', and 'participation' as highly overlapping
            # since colleges often issue skill/participation certificates.
            category_mismatch = True
            if user_cat == detected_cat:
                category_mismatch = False
            elif {user_cat, detected_cat}.issubset({'academic', 'professional', 'participation'}):
                category_mismatch = False

            # ---------------------------
            # 2. Multi-Stage Verification Pipeline
            # ---------------------------
            # Use the person's full name from account (e.g. user.first_name + last_name)
            # If empty, use username
            display_name = f"{request.user.first_name} {request.user.last_name}".strip()
            if not display_name:
                display_name = request.user.username
                
            verification = verify_certificate(
                system_name=display_name,
                ocr_text=ocr_text,
                file_path=document.file.path,
                category=user_cat
            )

            # Store Pipeline Results
            document.authenticity_status = verification['status'].lower()
            document.confidence_score = verification['score']
            document.confidence_level = verification['level']
            document.verification_details = verification['details']
            document.system_decision_explanation = verification['explanation']

            # If Category mismatch, mark as suspicious only if verifier confidence is not very high
            if category_mismatch and document.authenticity_status == 'valid':
                if document.confidence_score < 70:
                    document.authenticity_status = 'suspicious'
                    document.system_decision_explanation += "\n⚠️ USER CATEGORY MISMATCH: Document detected as " + detected_cat.upper()
                else:
                    document.system_decision_explanation += "\nℹ️ Note: User category mismatch ignored due to high authenticity confidence."
            document.save()

            # ---------------------------
            # Email Notification (Async/Background in real world)
            # ---------------------------
            try:
                send_document_status_email(
                    user=request.user,
                    document=document,
                    status="pending"
                )
            except Exception:
                pass

            return redirect('my_documents')

    else:
        form = DocumentUploadForm(user=request.user)


    return render(request, 'documents/upload.html', {'form': form})

@login_required
def my_documents(request):
    documents = Document.objects.filter(user=request.user)
    return render(request, 'documents/my_documents.html', {'documents': documents})


@login_required
def document_detail(request, pk):
    if request.user.role == 'admin':
        document = get_object_or_404(Document, pk=pk)
    else:
        document = get_object_or_404(Document, pk=pk, user=request.user)

    filtered_keywords = []

    if request.user.role == 'admin' and document.ocr_text:
        filtered_keywords = extract_keywords(document.ocr_text)

    return render(request, 'documents/document_detail.html', {
        'document': document,
        'filtered_keywords': filtered_keywords
    })

@admin_required
def admin_dashboard(request):
    total_users = get_user_model().objects.count()
    total_docs = Document.objects.count()
    pending_count = Document.objects.filter(status='pending').count()
    approved_docs = Document.objects.filter(status='approved').count()
    rejected_count = Document.objects.filter(status='rejected').count()
    total_verifications = VerificationLog.objects.count()

    # list of pending documents for table
    pending_docs = Document.objects.filter(status='pending')

    context = {
        'total_users': total_users,
        'total_docs': total_docs,
        'pending_count': pending_count,
        'approved_docs': approved_docs,
        'rejected_count': rejected_count,
        'total_verifications': total_verifications,
        'pending_docs': pending_docs
    }

    return render(request, 'documents/admin_dashboard.html', context)
@admin_required
def review_document(request, pk):
    document = get_object_or_404(Document, pk=pk)

    if request.method == 'POST':
        action = request.POST.get('action')
        remarks = request.POST.get('remarks')

        document.admin_remarks = remarks
        document.reviewed_at = timezone.now()

        if action == 'approve':
            document.status = 'approved'
            document.save()
            
            try:
                send_document_status_email(
                    user=document.user,
                    document=document,
                    status="approved"
                )
            except Exception:
                pass
            
            # Create verification record
            verification = Verification.objects.create(document=document)
            verification_url = f"{settings.SITE_URL}/verification/{verification.verification_id}/"
            qr = qrcode.make(verification_url)
            buffer = BytesIO()
            qr.save(buffer, format='PNG')
            verification.qr_code.save(f'qr_{verification.verification_id}.png', File(buffer), save=True)
            from verification.utils import send_certificate_email
            send_certificate_email(verification)

        elif action == 'suspicious':
            document.status = 'pending' # Keep pending for further investigation or mark specifically?
            # Actually, the user might want a separate status. 
            # For now, let's just update authenticity_status and keep it under review.
            document.authenticity_status = 'suspicious'
            document.save()
            messages.warning(request, f"Document {document.title} marked as suspicious.")

        elif action == 'fraud' or action == 'reject':
            document.status = 'rejected'
            document.authenticity_status = 'invalid'
            document.save()
            
            try:
                send_mail(
                    subject='Document Rejected',
                    message=f'Hello {document.user.username},\n\nYour document "{document.title}" was reviewed and rejected as it could not be verified.\nRemarks: {remarks}',
                    from_email=getattr(settings, 'DEFAULT_FROM_EMAIL', 'admin@example.com'),
                    recipient_list=[document.user.email],
                    fail_silently=True,
                )
            except Exception:
                pass
            messages.error(request, f"Document {document.title} marked as invalid/fraud.")

        return redirect('admin_dashboard')

    return render(request, 'documents/review_document.html', {'document': document})
@login_required
def secure_file_view(request, pk):
    document = Document.objects.get(pk=pk)

    if request.user == document.user or request.user.role == 'admin':
        return FileResponse(document.file.open())
    return HttpResponseForbidden()

@login_required
def reject_document(request, pk):

    document = get_object_or_404(Document, pk=pk)

    if request.user.role != 'admin':
        return HttpResponseForbidden("Not allowed")

    remarks = request.POST.get('remarks', 'Document did not meet verification requirements.')

    document.status = 'rejected'
    document.admin_remarks = remarks
    document.save()

    # 📧 Send rejection email
    send_document_status_email(
        user=document.user,
        document=document,
        status="rejected",
        remarks=remarks
    )

    # 📝 Log admin action
    AdminActionLog.objects.create(
        admin=request.user,
        action=f"Rejected document {document.title}"
    )

    return redirect('admin_dashboard')



def generate_file_hash(file):
    sha256 = hashlib.sha256()
    for chunk in file.chunks():
        sha256.update(chunk)
    file.seek(0)
    return sha256.hexdigest()

@login_required
def download_qr(request, pk):
    document = get_object_or_404(Document, pk=pk, user=request.user)

    verification = getattr(document, 'verification', None)

    if verification and verification.qr_code:
        response = FileResponse(verification.qr_code.open(), as_attachment=True, filename=f'qr_{verification.verification_id}.png')
        return response

    return HttpResponse("QR not available")



def approve_document(request, pk):

    document = Document.objects.get(id=pk)

    # Update document status
    document.status = "approved"
    document.reviewed_at = timezone.now()
    document.save()

    # Create verification record
    verification = Verification.objects.create(
        document=document
    )

    # Generate verification link
    verification_url = f"{settings.SITE_URL}/verification/{verification.verification_id}/"

    # Generate QR code
    qr = qrcode.make(verification_url)
    buffer = BytesIO()
    qr.save(buffer, format='PNG')

    verification.qr_code.save(
        f'qr_{verification.verification_id}.png',
        File(buffer),
        save=True
    )

    # Send email with PDF certificate
    send_certificate_email(verification)

    messages.success(request,"Document approved and certificate sent to user email.")

    return redirect("admin_dashboard")

@admin_required
def admin_dashboard_data(request, data_type):

    if data_type == 'users':
        users = get_user_model().objects.all()
        html = render_to_string('dashboard_data/users.html', {'users': users})

    elif data_type == 'documents':
        docs = Document.objects.all()
        html = render_to_string('dashboard_data/documents.html', {'docs': docs})

    elif data_type == 'approved':
        docs = Document.objects.filter(status='approved')
        html = render_to_string('dashboard_data/documents.html', {'docs': docs})

    elif data_type == 'pending':
        docs = Document.objects.filter(status='pending')
        html = render_to_string('dashboard_data/documents.html', {'docs': docs})

    elif data_type == 'rejected':
        docs = Document.objects.filter(status='rejected')
        html = render_to_string('dashboard_data/documents.html', {'docs': docs})

    elif data_type == 'verifications':
        logs = VerificationLog.objects.select_related('verification').all()
        html = render_to_string('dashboard_data/logs.html', {'logs': logs})

    else:
        html = "<p>No data found</p>"

    return HttpResponse(html)



@admin_required
def admin_users(request):
    users = get_user_model().objects.all()
    return render(request, 'admin/users.html', {'users': users})


@admin_required
def admin_documents(request):
    status = request.GET.get('status')
    
    if status:
        docs = Document.objects.filter(status=status)
    else:
        docs = Document.objects.all()

    return render(request, 'admin/documents.html', {'documents': docs})


@admin_required
def admin_verifications(request):
    from verification.models import VerificationLog
    logs = VerificationLog.objects.all().order_by('-verified_at')
    return render(request, 'admin/verifications.html', {'logs': logs})
from celery import shared_task
from documents.models import Document
from documents.utils import extract_text_from_file
from documents.certificate_verifier import rule1_verify_name
from core.email_service import send_document_status_email
import logging

logger = logging.getLogger(__name__)

@shared_task
def process_document_task(document_id):
    try:
        document = Document.objects.get(id=document_id)
    except Document.DoesNotExist:
        return "Document not found"

    try:
        # OCR extraction
        ocr_text = extract_text_from_file(document.file)
        document.ocr_text = ocr_text
        document.detected_text = ocr_text

        # Name Match (using user's full name)
        full_name = document.user.get_full_name().strip() or document.user.username
        name_verification = rule1_verify_name(full_name, ocr_text)
        match_result = "Name Match" if name_verification['passed'] else "Name Mismatch"
        
        if match_result == "Name Mismatch":
            from documents.name_matcher import compare_names
            if compare_names(full_name, ocr_text) == "Name Match":
                match_result = "Name Match"
            elif full_name.lower() in ocr_text.lower():
                match_result = "Name Match"
            else:
                account_tokens = [t for t in full_name.lower().split() if len(t) > 1]
                matched_tokens = sum(1 for token in account_tokens if token in ocr_text.lower())
                if account_tokens and (matched_tokens / len(account_tokens)) >= 0.5:
                    match_result = "Name Match"

        # Update document flags based purely on Name Matching
        if match_result == "Name Match":
            document.name_mismatch = False
            document.authenticity_status = 'original' # "Valid"
            document.admin_remarks = f"Valid: Name perfectly matched. Score: {name_verification.get('score', 0):.2f}"
        else:
            document.name_mismatch = True
            document.authenticity_status = 'suspicious' # "Fake"
            document.admin_remarks = f"Fake: Name on certificate does not match account name. Score: {name_verification.get('score', 0):.2f}. Awaiting Admin manual review."

        # Retain overall document status as pending for admin review
        document.save()

        # Send pending email to user
        try:
            send_document_status_email(user=document.user, document=document, status="pending")
        except Exception:
            pass
            
        return "Processed successfully"
    except Exception as e:
        logger.error(f"Error processing document {document_id}: {e}")
        document.status = 'rejected'
        document.admin_remarks = f"Processing error: {str(e)}"
        document.save()
        return "Error"

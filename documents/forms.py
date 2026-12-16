from django import forms
from .models import Document
from .utils import generate_file_hash, extract_text_from_file
from .name_matcher import compare_names
import os

ALLOWED_TYPES = ['pdf', 'png', 'jpg', 'jpeg', 'webp','svg']

class DocumentUploadForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ['title', 'category', 'subcategory', 'description', 'file']

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

    def clean_file(self):
        file = self.cleaned_data.get('file')

        if not file:
            return file

        ext = os.path.splitext(file.name)[1].lower().replace('.', '')

        if ext not in ALLOWED_TYPES:
            raise forms.ValidationError(
                "Unsupported file type. Only PDF, PNG, JPG, JPEG, WEBP, SVG allowed."
            )

        if file.size > 5 * 1024 * 1024:
            raise forms.ValidationError("File size must be under 5MB")

        # ---------------------------------------------------------
        # 1. OCR and Name Matching (Extraction for Pipeline)
        # ---------------------------------------------------------
        # Extract OCR text
        ocr_text = extract_text_from_file(file)
        file.seek(0) # Reset file pointer after reading for OCR
        
        # We will let the full verification pipeline in the view handle the status.
        # But we do a very basic check here to prevent obvious spam/wrong files.
        if not ocr_text or len(ocr_text) < 10:
             raise forms.ValidationError("Could not extract enough text from the file. Please upload a clear document.")

        # Match with logged-in user (lenient check)
        # if not self.user:
        #      raise forms.ValidationError("User session expired. Please log in again.")
             
        # ---------------------------------------------------------
        # 2. Duplicate Check
        # ---------------------------------------------------------
        file_hash = generate_file_hash(file)
        file.seek(0)

        if Document.objects.filter(file_hash=file_hash).exists():
            raise forms.ValidationError(
                "This document has already been uploaded."
            )

        self.cleaned_data['file_hash'] = file_hash
        self.cleaned_data['ocr_text'] = ocr_text

        return file
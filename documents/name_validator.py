import pytesseract
import cv2
import os

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

os.environ["TESSDATA_PREFIX"] = r"C:\Program Files\Tesseract-OCR\tessdata"
from .utils import extract_text_from_file

def extract_text_from_certificate(file_path):
    """
    Extracted text from certificate using the robust logic in utils.py
    """
    try:
        with open(file_path, 'rb') as f:
            # Create a mock file object that has a content_type attribute
            # since extract_text_from_file uses it to distinguish between image/pdf
            class MockFile:
                def __init__(self, file_obj, path):
                    self._file = file_obj
                    self.name = path
                    self.content_type = 'image/jpeg' if path.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) else 'application/pdf'
                def read(self, *args): return self._file.read(*args)
                def seek(self, *args): return self._file.seek(*args)
                def __getattr__(self, name): return getattr(self._file, name)

            mock_file = MockFile(f, file_path)
            return extract_text_from_file(mock_file)
    except Exception as e:
        return f"Extraction Error: {str(e)}"
from PIL import Image, ImageFilter
import pytesseract
from pdf2image import convert_from_bytes
import os
import hashlib
import re

IMPORTANT_KEYWORDS = [
    "university",
    "certificate",
    "degree",
    "faculty",
    "course",
    "name",
    "date",
    "registration",
    "roll",
    "id",
    "year",
    "issued",
    "authority"
]

def extract_keywords(ocr_text):
    found = []

    text = ocr_text.lower()

    for word in IMPORTANT_KEYWORDS:
        if word in text:
            found.append(word.title())

    # Extract possible names (simple pattern)
    names = re.findall(r'[A-Z][a-z]+ [A-Z][a-z]+', ocr_text)
    found.extend(names[:3])  # limit names

    # Extract year
    years = re.findall(r'\b(19|20)\d{2}\b', ocr_text)
    found.extend(years)

    return list(set(found))

def generate_file_hash(file):

    sha256 = hashlib.sha256()

    for chunk in file.chunks():
        sha256.update(chunk)

    return sha256.hexdigest()

# ⚠️ Set Tesseract path (Windows)
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'


def extract_text_from_file(file):
    import cv2
    import numpy as np
    from PIL import Image
    import pytesseract

    text_results = []
    try:
        import mimetypes
        mime_type, _ = mimetypes.guess_type(file.name)
        is_image = mime_type and mime_type.startswith('image')
        is_pdf = mime_type == 'application/pdf'
        
        # If Image
        if is_image:
            image_pil = Image.open(file)
            w, h = image_pil.size
            
            # 1. Base Preprocessing (2x Upscale + Grayscale)
            try:
                resamp = getattr(Image, "Resampling", Image).LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS
                image_pil_2x = image_pil.resize((w * 2, h * 2), resamp)
            except:
                image_pil_2x = image_pil.resize((w * 2, h * 2), Image.BICUBIC)

            img_np = np.array(image_pil_2x)
            if len(img_np.shape) == 3:
                gray = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
            else:
                gray = img_np

            # PASS 1: CLEAN ENGLISH (High reliability for standard text)
            pass1 = pytesseract.image_to_string(gray, lang='eng', config='--psm 3')
            if pass1.strip(): text_results.append(pass1)

            # PASS 2: MIXED LANGUAGE + CONTRAST ENHANCEMENT
            xp = [0, 64, 128, 192, 255]
            fp = [0, 16, 128, 240, 255]
            x = np.arange(256)
            table = np.interp(x, xp, fp).astype('uint8')
            contrast_gray = cv2.LUT(gray, table)
            
            kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
            sharpened = cv2.filter2D(contrast_gray, -1, kernel)
            
            pass2 = pytesseract.image_to_string(sharpened, lang='eng+tam', config='--psm 3')
            if pass2.strip(): text_results.append(pass2)

            # PASS 3: THRESHOLD FALLBACK
            if len("\n".join(text_results).strip()) < 100:
                thresh = cv2.adaptiveThreshold(sharpened, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                             cv2.THRESH_BINARY, 11, 2)
                pass3 = pytesseract.image_to_string(thresh, lang='eng+tam', config='--psm 11')
                if pass3.strip(): text_results.append(pass3)
            
            # PASS 4: ORIENTATION FALLBACK (For horizontally rotated documents like Aadhaar)
            current_text = "\n".join(text_results)
            if not bool(re.search(r'\b\d{4}\s?\d{4}\s?\d{4}\b', current_text)) and not bool(re.search(r'\b[A-Z]{5}\d{4}[A-Z]\b', current_text)):
                gray_ccw = cv2.rotate(gray, cv2.ROTATE_90_COUNTERCLOCKWISE)
                pass_ccw = pytesseract.image_to_string(gray_ccw, lang='eng', config='--psm 3')
                if pass_ccw.strip(): text_results.append(pass_ccw)
                
                gray_cw = cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE)
                pass_cw = pytesseract.image_to_string(gray_cw, lang='eng', config='--psm 3')
                if pass_cw.strip(): text_results.append(pass_cw)

            text = "\n---\n".join(text_results)

        # If PDF
        elif is_pdf:
            from pdf2image import convert_from_bytes
            images = convert_from_bytes(file.read())
            pdf_text = []
            for img in images:
                pdf_text.append(pytesseract.image_to_string(img, lang='eng+tam'))
            text = "\n".join(pdf_text)
        else:
            text = "Unsupported file type"

    except Exception as e:
        text = f"OCR Error: {str(e)}"

    return text
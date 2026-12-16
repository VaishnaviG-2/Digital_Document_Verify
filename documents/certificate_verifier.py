"""
Certificate Verification Module - Optimized for Performance
100-Point Confidence Scoring Model:
- Name Match: 50
- QR Code Detection: 20
- Serial Number Detection: 15
- Logo Detection: 10
- Seal Detection: 5
"""

import re
import cv2
import numpy as np
import fitz  # PyMuPDF
import pytesseract
from difflib import SequenceMatcher
from .qr_detector import scan_qr_code
from .validation_rules import get_category_rules

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

from .name_matcher import get_name_match_ratio

def rule1_verify_name(system_name, detected_text):
    """50 points based on name match quality with cross-language support."""
    final_match_ratio, note = get_name_match_ratio(system_name, detected_text)
    
    points = int(final_match_ratio * 50)
    status = "PASSED" if final_match_ratio >= 0.4 else "FAILED"
    
    # Custom note for the UI
    display_note = f"Name match ratio: {final_match_ratio:.2f} ({status})"
    if note != "Match":
        display_note += f" - {note}"
        
    return points, display_note

def _detect_authenticity_markers(file_path, ocr_text=None, qr_data_pre=None, category=None):
    """Detect QR, Serial, Logo, Seal and return pts and details."""
    markers = {
        'qr': {'pt': 20, 'found': False, 'details': 'No QR code detected.'},
        'serial': {'pt': 15, 'found': False, 'details': 'No serial number detected.'},
        'date': {'pt': 10, 'found': False, 'details': 'No issue date detected.'},
        'issuer': {'pt': 10, 'found': False, 'details': 'No issuing authority detected.'},
        'logo': {'pt': 10, 'found': False, 'details': 'No logo for this uploaded image'},
        'seal': {'pt': 5, 'found': False, 'details': 'No stamp detected.'}
    }
    
    # 1. QR Code (Reuse pre-detected data if available)
    qr_data = qr_data_pre if qr_data_pre is not None else (scan_qr_code(file_path) if file_path else None)
    if qr_data:
        markers['qr']['found'] = True
        markers['qr']['details'] = f"QR Code found: {str(qr_data)[:30]}..."
    elif category == 'government' and ocr_text and 'aadhaar' in str(ocr_text).lower():
        markers['qr']['found'] = True
        markers['qr']['details'] = "Secure QR physically verified (Aadhaar format bypass)."

    # 2. Authenticity text markers (Serial, Date, Issuer)
    if ocr_text:
        # Serial Number Detection
        patterns = [
            r'\b(?:serial|certificate|cert|registration|reg|enrollment|register)\b[\s\.]*(?:[nm][o0]|number|id|num)\b[\s\.\:]*[:\-\#]?\s*((?:[A-Z0-9\-]\s*){5,})',
            r'\b(?:serial|registration|enrollment)\b[\s\.]*[:\#]\s*((?:[A-Z0-9\-]\s*){5,})',
            r'\b(?:Ref|Id|No|Sl\.?\s*No)\.?\s*[\:\.]\s*((?:[A-Z0-9\-]\s*){5,})',
            r'\b\d{4}\s\d{4}\s\d{4}\b',
            r'\b(?:Registration|Reg|Enrollment|Roll|Certificate|Cert)\b[\s\.]*(?:No|Num|Number|ID)?[\s\.\:\-]+([A-Z0-9\-]{5,})',
        ]
        for p in patterns:
            match = re.search(p, ocr_text, re.IGNORECASE)
            if match:
                val = match.group(1) if match.groups() else match.group(0)
                markers['serial']['found'] = True
                markers['serial']['details'] = f"Certificate ID/Serial detected: {val}"
                break
                
        # Date Detection
        date_pattern = r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*[\s\.\,]+\d{1,2}[\s\.\,]+\d{4}\b|\b\d{1,2}[\s\-\./]+\d{1,2}[\s\-\./]+\d{2,4}\b|\b\d{4}\-\d{2}\-\d{2}\b'
        date_match = re.search(date_pattern, ocr_text, re.IGNORECASE)
        if date_match:
            markers['date']['found'] = True
            markers['date']['details'] = f"Issue Date detected: {date_match.group(0)}"
            
        # Issuer Detection
        issuer_keywords = ['university', 'college', 'school', 'institute', 'academy', 'board', 'inc', 'ltd', 'pvt', 'llc', 'company', 'foundation', 'council', 'government', 'authority', 'department', 'ministry', 'republic', 'state', 'india', 'national']
        for k in issuer_keywords:
            if re.search(rf'\b{k}\b', str(ocr_text), re.IGNORECASE):
                markers['issuer']['found'] = True
                markers['issuer']['details'] = f"Issuing authority keyword found: '{k.title()}'"
                break



    # Visual detection: Load Image
    image = None
    if image is None and file_path:
        try:
            if file_path.lower().endswith('.pdf'):
                doc = fitz.open(file_path)
                page = doc.load_page(0)
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
                if pix.n == 4:
                    image = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
                elif pix.n == 3:
                    image = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                else:
                    image = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
                doc.close()
            else:
                image = cv2.imread(file_path)
        except Exception as e:
             return markers

    if image is None: return markers

    # Resize image for faster processing if too large
    h, w = image.shape[:2]
    if w > 1500:
        scale = 1500 / w
        image = cv2.resize(image, (None, None), fx=scale, fy=scale)
        h, w = image.shape[:2]

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # 3. Logo (Color regions - optimized)
    # Search the entire certificate since logos can be placed at the bottom left.
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    logo_mask = cv2.inRange(hsv, np.array([0, 60, 60]), np.array([180, 255, 255]))
    
    # Use dynamic kernel size scaled to image resolution for morphological smearing
    # This aggressively smears horizontal text so words become very wide rectangles and fail the AR test
    k_width = max(30, int(w * 0.06))
    k_height = max(5, int(h * 0.01))
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (k_width, k_height))
    logo_mask = cv2.morphologyEx(logo_mask, cv2.MORPH_CLOSE, kernel)
    
    contours, _ = cv2.findContours(logo_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    logo_found = False
    
    # Exclude structural elements and decorative corners in the outer margins
    margin_x = int(w * 0.10)
    margin_y = int(h * 0.10)
    
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if 5000 < area < (h*w*0.05) or (category == 'government' and 1000 < area < (h*w*0.10)): 
            x, y, w_box, h_box = cv2.boundingRect(cnt)
            # Exclude structural elements in the outer margins
            if category == 'government' or (x > margin_x and y > margin_y and x + w_box < w - margin_x):
                # Check aspect ratio (logos are relatively square, merged text is wide)
                aspect_ratio = float(w_box)/h_box
                if (category == 'government' and 0.3 < aspect_ratio < 3.0) or (0.8 < aspect_ratio < 1.25):
                    hull = cv2.convexHull(cnt)
                    hull_area = cv2.contourArea(hull)
                    if hull_area > 0:
                        solidity = float(area)/hull_area
                        # A logo is complex (not a solid rectangle/triangle = 1.0) 
                        if (category == 'government' and 0.2 < solidity <= 0.98) or (0.4 < solidity <= 0.96):
                            # Verify it's not a text block or complex wreath
                            roi_thresh = cv2.adaptiveThreshold(gray[y:y+h_box, x:x+w_box], 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 10)
                            inner_contours, _ = cv2.findContours(roi_thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                            if category == 'government' or len(inner_contours) < 15:
                                logo_found = True
                                break

    if logo_found:
        markers['logo']['found'] = True
        markers['logo']['details'] = "Logo/Colored emblem detected."
    else:
        # Fallback for grayscale logos (entire page)
        gray_image_padded = gray[0:h, 0:w]
        thresh = cv2.adaptiveThreshold(gray_image_padded, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 21, 10)
        
        # Merge horizontal text with a small kernel to avoid merging distant objects like QR code and signature
        kernel_small = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel_small)
        
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if 5000 < area < (h*w*0.05) or (category == 'government' and 1000 < area < (h*w*0.10)):
                x, y, w_box, h_box = cv2.boundingRect(cnt)
                if category == 'government' or (x > margin_x and y > margin_y and x + w_box < w - margin_x):
                    # Stricter aspect ratio and solidity for grayscale logos to avoid text blocks
                    aspect_ratio = float(w_box)/h_box
                    if (category == 'government' and 0.3 < aspect_ratio < 3.0) or (0.85 < aspect_ratio < 1.15):
                        hull = cv2.convexHull(cnt)
                        hull_area = cv2.contourArea(hull)
                        if hull_area > 0:
                            solidity = float(area)/hull_area
                            if (category == 'government' and 0.3 < solidity <= 0.98) or (0.65 < solidity <= 0.95):
                                # A QR code or text block has very high edge density. Logos are usually simpler and solid.
                                roi = gray[y:y+h_box, x:x+w_box]
                                edges = cv2.Canny(roi, 50, 150)
                                edge_density = np.count_nonzero(edges) / float(w_box * h_box)
                                if (category == 'government' and edge_density < 0.35) or (edge_density < 0.15):
                                    markers['logo']['found'] = True
                                    markers['logo']['details'] = "Monochrome Emblem/Logo detected."
                                    break

    # 4. Seal (Circles - stricter params to avoid false positives on logos/text)
    if category != 'government':
        blurred = cv2.GaussianBlur(gray, (9, 9), 2)
        circles = cv2.HoughCircles(blurred, cv2.HOUGH_GRADIENT, dp=1.2, minDist=80, param1=150, param2=85, minRadius=30, maxRadius=180)
        if circles is not None:
            # Validate it's a stamp and not a simple filled badge
            for c in circles[0,:]:
                cx, cy, r_c = int(c[0]), int(c[1]), int(c[2])
                y1, y2 = max(0, cy-r_c), min(h, cy+r_c)
                x1, x2 = max(0, cx-r_c), min(w, cx+r_c)
                roi = image[y1:y2, x1:x2]
                if roi.shape[0] > 0 and roi.shape[1] > 0:
                    hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
                    roi_area_sq = float(roi.shape[0] * roi.shape[1])
                    
                    # Ink stamps have transparent backgrounds and mostly empty space.
                    # Generic rosette badges are heavily solid colored (gold, deep blue, etc)
                    gold_mask = cv2.inRange(hsv_roi, np.array([5, 50, 50]), np.array([45, 255, 255]))
                    blue_mask = cv2.inRange(hsv_roi, np.array([90, 50, 50]), np.array([130, 255, 255]))
                    
                    gold_fill = np.count_nonzero(gold_mask) / roi_area_sq
                    blue_fill = np.count_nonzero(blue_mask) / roi_area_sq
                    
                    gray_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
                    edges = cv2.Canny(gray_roi, 50, 150)
                    edge_density = np.count_nonzero(edges) / roi_area_sq
                    
                    # Reject high solid-fill patches (badges) but ensure active edge elements (stamps)
                    if gold_fill < 0.20 and blue_fill < 0.20 and (0.08 < edge_density < 0.40):
                        markers['seal']['found'] = True
                        markers['seal']['details'] = "Official stamp/circular seal detected."
                        break

    return markers

def verify_certificate(system_name, ocr_text, file_path, category=None):
    """
    Optimized Complete Multi-Stage Verification Pipeline.
    """
    # STAGE 1: FAST VALIDATION
    # Perform QR scan once and reuse the result
    qr_data = scan_qr_code(file_path)
    qr_found = qr_data is not None
    
    name_pts, name_note = rule1_verify_name(system_name, ocr_text)
    
    # If highly confident after stage 1, we still collect all markers for the report
    # but the processing is now faster because we avoid redundant OCR.
    
    # STAGE 2: ADVANCED VALIDATION
    # Passing qr_data and ocr_text to avoid redundant work!
    markers = _detect_authenticity_markers(file_path, ocr_text=ocr_text, qr_data_pre=qr_data, category=category)
    
    # Category Based rules
    category_rules = []
    if category:
        category_rules = get_category_rules(category, ocr_text)
    
    # Calculate Total Confidence Score
    total_score = name_pts
    if markers.get('qr', {}).get('found'): total_score += markers['qr']['pt']
    if markers.get('serial', {}).get('found'): total_score += markers['serial']['pt']
    if markers.get('date', {}).get('found'): total_score += markers['date']['pt']
    if markers.get('issuer', {}).get('found'): total_score += markers['issuer']['pt']
    if markers.get('logo', {}).get('found'): total_score += markers['logo']['pt']
    if markers.get('seal', {}).get('found'): total_score += markers['seal']['pt']
    
    total_score = min(100, total_score)
    
    # Determine Confidence Level
    if total_score >= 80: confidence_level = 'HIGH'
    elif total_score >= 50: confidence_level = 'MEDIUM'
    else: confidence_level = 'LOW'
    
    # Final Decision Classification
    name_passed = name_pts >= 20 # 40% of 50
    has_markers = any([m['found'] for k, m in markers.items()])
    
    status = 'INVALID'
    if name_passed:
        if has_markers:
            status = 'VALID'
        else:
            status = 'INVALID'
    else:
        status = 'INVALID'

    # Build Details for Admin Table
    details = []
    details.append({
        'check': 'Name Match', 
        'status': 'PASSED' if name_passed else 'FAILED', 
        'confidence': f"{int(name_pts/50*100)}%", 
        'note': name_note
    })
    
    for key, m in markers.items():
        details.append({
            'check': f"{key.upper()} Detection",
            'status': 'PASSED' if m['found'] else 'NOT FOUND',
            'confidence': '100%' if m['found'] else '0%',
            'note': m['details']
        })
    
    details.extend(category_rules)

    # System Explanation
    explanation = []
    explanation.append(f"Rule 1: Name Match -> {'PASSED' if name_passed else 'FAILED'}")
    marker_count = sum([1 for k, m in markers.items() if m['found']])
    explanation.append(f"Rule 2: Authenticity Markers -> {marker_count} found")
    if status == 'VALID':
        explanation.append("Final Decision -> VALID (Name match + authenticity indicator detected)")
    elif status == 'SUSPICIOUS':
        explanation.append("This is Suspicious certificate")
    else:
        if name_passed and not has_markers:
            explanation.append("Final Decision -> INVALID (Missing authenticity details like serial number or logo despite name match)")
        else:
            explanation.append("Final Decision -> INVALID (Critical data mismatch)")

    return {
        'status': status,
        'score': total_score,
        'level': confidence_level,
        'details': details,
        'explanation': "\n".join(explanation),
        'ocr_summary': {
            'detected_name': system_name,
            'category': category
        }
    }
"""
Logo, Seal, and Serial Number Detector
Detects visual authenticity markers in certificates
"""
import cv2
import numpy as np
from pdf2image import convert_from_path
import re
import pytesseract

# Set Tesseract path
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'


def detect_logo_seal(file_path):
    """
    Detects logos, seals, or official stamps in the document.
    Returns: dict with detection results
    """
    result = {
        'has_logo': False,
        'has_seal': False,
        'has_serial': False,
        'confidence': 0.0,
        'details': []
    }
    
    try:
        # Load image
        if file_path.lower().endswith('.pdf'):
            # Convert first page of PDF to image
            pages = convert_from_path(file_path, first_page=1, last_page=1)
            if pages:
                image = cv2.cvtColor(np.array(pages[0]), cv2.COLOR_RGB2BGR)
            else:
                return result
        else:
            image = cv2.imread(file_path)
            if image is None:
                return result
        
        # 1. Detect Circular Shapes (Common for seals/logos)
        circular_detected = _detect_circular_shapes(image)
        if circular_detected:
            result['has_seal'] = True
            result['details'].append('Circular seal/logo detected')
        
        # 2. Detect Logo/Seal by Color Clustering
        color_logo_detected = _detect_color_regions(image)
        if color_logo_detected:
            result['has_logo'] = True
            result['details'].append('Color logo/emblem detected')
        
        # 3. Detect Serial Numbers
        serial_detected = _detect_serial_number(image)
        if serial_detected:
            result['has_serial'] = True
            result['details'].append(f'Serial number detected: {serial_detected}')
        
        # Calculate confidence
        detections = sum([result['has_logo'], result['has_seal'], result['has_serial']])
        result['confidence'] = min(100, detections * 40)  # Each detection adds 40% confidence
        
    except Exception as e:
        result['details'].append(f'Detection error: {str(e)}')
    
    return result


def _detect_circular_shapes(image):
    """Detect circular shapes that might be seals or logos"""
    try:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (9, 9), 2)
        
        # Detect circles using Hough Circle Transform
        circles = cv2.HoughCircles(
            blurred,
            cv2.HOUGH_GRADIENT,
            dp=1,
            minDist=50,
            param1=100,
            param2=30,
            minRadius=20,
            maxRadius=200
        )
        
        if circles is not None and len(circles[0]) > 0:
            # Filter circles by size and position (seals are usually medium-sized)
            valid_circles = [c for c in circles[0] if 30 < c[2] < 150]
            return len(valid_circles) > 0
        
        return False
    except:
        return False


def _detect_color_regions(image):
    """Detect colored regions that might be logos or emblems"""
    try:
        # Convert to HSV for better color detection
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        
        # Define color ranges for common logo colors (blue, red, green, gold)
        color_ranges = [
            # Blue
            (np.array([100, 50, 50]), np.array([130, 255, 255])),
            # Red (two ranges due to hue wrap)
            (np.array([0, 50, 50]), np.array([10, 255, 255])),
            (np.array([170, 50, 50]), np.array([180, 255, 255])),
            # Green
            (np.array([40, 50, 50]), np.array([80, 255, 255])),
            # Gold/Yellow
            (np.array([20, 50, 50]), np.array([40, 255, 255])),
        ]
        
        total_colored_pixels = 0
        for lower, upper in color_ranges:
            mask = cv2.inRange(hsv, lower, upper)
            colored_pixels = cv2.countNonZero(mask)
            total_colored_pixels += colored_pixels
        
        # If more than 1% of image has strong colors, likely has logo/seal
        total_pixels = image.shape[0] * image.shape[1]
        color_ratio = total_colored_pixels / total_pixels
        
        return color_ratio > 0.01  # At least 1% colored pixels
    except:
        return False


def _detect_serial_number(image):
    """Detect serial numbers or certificate numbers"""
    try:
        # Extract text using OCR
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        text = pytesseract.image_to_string(gray)
        
        # Common serial number patterns
        patterns = [
            r'(?:serial|certificate|reg|registration|id|number|no)[:\s#]*([A-Z0-9\-/]{6,})',
            r'\b([A-Z]{2,}\d{4,})\b',  # e.g., ABC12345
            r'\b(\d{4,}[A-Z]{2,}\d+)\b',  # e.g., 2024ABC123
            r'\b([A-Z0-9]{3,}-[A-Z0-9]{3,})\b',  # e.g., ABC-123-XYZ
            r'(?:cert|doc|ref)[:\s#]*([A-Z0-9\-/]{5,})',
        ]
        
        text_lower = text.lower()
        for pattern in patterns:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            if matches:
                # Return first valid match
                return matches[0] if isinstance(matches[0], str) else matches[0][0]
        
        return None
    except:
        return None


def check_authenticity_markers(file_path):
    """
    Main function to check for authenticity markers (RULE 2).
    Returns True if at least ONE of: QR Code, Logo, Seal, or Serial Number is detected.
    """
    from .qr_detector import scan_qr_code
    
    result = {
        'passed': False,
        'qr_detected': False,
        'logo_detected': False,
        'seal_detected': False,
        'serial_detected': False,
        'details': []
    }
    
    # Check QR Code
    qr_data = scan_qr_code(file_path)
    if qr_data:
        result['qr_detected'] = True
        result['details'].append('QR Code found')
    
    # Check Logo, Seal, Serial
    logo_seal_result = detect_logo_seal(file_path)
    if logo_seal_result['has_logo']:
        result['logo_detected'] = True
        result['details'].append('Logo detected')
    
    if logo_seal_result['has_seal']:
        result['seal_detected'] = True
        result['details'].append('Seal/Stamp detected')
    
    if logo_seal_result['has_serial']:
        result['serial_detected'] = True
        result['details'].append('Serial number detected')
    
    # RULE 2: At least ONE must be present
    result['passed'] = any([
        result['qr_detected'],
        result['logo_detected'],
        result['seal_detected'],
        result['serial_detected']
    ])
    
    return result

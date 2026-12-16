import cv2
import numpy as np
import os
import fitz  # PyMuPDF
import zxingcpp

try:
    from pyzbar.pyzbar import decode as pyzbar_decode
    HAS_PYZBAR = True
except Exception:
    HAS_PYZBAR = False

def scan_qr_code(file_path):
    # Check if it's a PDF
    if file_path.lower().endswith('.pdf'):
        try:
            doc = fitz.open(file_path)
            # Convert up to the first 2 pages
            for page_num in range(min(2, doc.page_count)):
                page = doc.load_page(page_num)
                # Zoom for better resolution to maintain QR clarity
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.h, pix.w, pix.n)
                
                # Convert to BGR for OpenCV / PyZBar
                if pix.n == 4:
                    image = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
                elif pix.n == 3:
                    image = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                else:
                    image = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
                    
                data = _detect_qr_in_image(image)
                if data:
                    doc.close()
                    return data
            doc.close()
        except Exception as e:
            # Log error or handle gracefully
            print(f"Error converting PDF to image with PyMuPDF: {e}")
            return None
    else:
        # Load standard image
        image = cv2.imread(file_path)
        if image is None:
            return None
        return _detect_qr_in_image(image)

    return None

def _detect_qr_in_image(image):
    # Aadhaar/Govt QRs are massive and sometimes blurry.
    # We must try multiple preprocessing states for zxingcpp.
    
    def try_decode(img):
        try:
            results = zxingcpp.read_barcodes(img)
            for result in results:
                if result.text:
                    return result.text
                elif hasattr(result, 'bytes') and result.bytes:
                    return result.bytes.hex()
        except:
            pass
            
        if HAS_PYZBAR:
            try:
                decoded_objects = pyzbar_decode(img)
                for obj in decoded_objects:
                    if obj.data:
                        try:
                            return obj.data.decode('utf-8')
                        except UnicodeDecodeError:
                            return obj.data.hex()
            except:
                pass
                
        return None

    # 1. Original BGR
    res = try_decode(image)
    if res: return res

    # 2. Grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    res = try_decode(gray)
    if res: return res

    # 3. Multi-scale (Zoom out for dense QRs, Zoom in for standard)
    scales = [0.5, 0.25, 2.0, 1.5]
    for scale in scales:
        h, w = gray.shape
        resized = cv2.resize(gray, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)
        res = try_decode(resized)
        if res: return res

    # 4. Otsu Thresholding (extreme contrast)
    _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    res = try_decode(thresh)
    if res: return res
    for scale in [0.5, 0.25]:
        h, w = thresh.shape
        resized = cv2.resize(thresh, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_NEAREST)
        res = try_decode(resized)
        if res: return res

    # 5. Focused Cropping (Isolating the QR often helps zxingcpp)
    h, w = gray.shape
    crops = [
        gray[h//2:h, w//2:w], # Bottom-right
        gray[h//2:h, 0:w//2], # Bottom-left
        gray[0:h//2, w//2:w], # Top-right
        gray[h//4:3*h//4, w//4:3*w//4], # Center
    ]
    for crop in crops:
        res = try_decode(crop)
        if res: return res
        # Dense QRs sometimes need to be larger to be read clearly
        crop_up = cv2.resize(crop, (0,0), fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        res = try_decode(crop_up)
        if res: return res

    # Fallback to OpenCV QRCodeDetector
    detector = cv2.QRCodeDetector()

    # 1. Try standard detection first
    data, bbox, _ = detector.detectAndDecode(image)
    if data:
        return data

    # 2. Preprocess: Grayscale + Multi-pass Thresholding
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # Pass 2.1: Sharpening (helps with small/blurry QRs)
    kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
    sharpened = cv2.filter2D(gray, -1, kernel)
    
    # Pass 2.2: OTSU Thresholding on sharpened image
    _, thresh = cv2.threshold(sharpened, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    data, _, _ = detector.detectAndDecode(thresh)
    if data:
        return data

    # Pass 2.3: Adaptive Thresholding
    adaptive_thresh = cv2.adaptiveThreshold(sharpened, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                          cv2.THRESH_BINARY, 11, 2)
    data, _, _ = detector.detectAndDecode(adaptive_thresh)
    if data:
        return data

    # 3. Multi-scale search (Rescale up/down)
    scales = [0.5, 1.5, 2.0]
    for scale in scales:
        h, w = gray.shape
        resized = cv2.resize(gray, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_CUBIC)
        data, _, _ = detector.detectAndDecode(resized)
        if data:
            return data

    # 4. Try Focused Cropping (bottom right often contains QR)
    h, w = gray.shape
    crops = [
        # Common locations for QR certificates
        gray[h//2:h, w//2:w], # Bottom-right
        gray[h//2:h, 0:w//2], # Bottom-left
        gray[0:h//2, w//2:w], # Top-right
        gray[h//4:3*h//4, w//4:3*w//4], # Center
    ]
    for crop in crops:
        data, _, _ = detector.detectAndDecode(crop)
        if data:
            return data

    return None
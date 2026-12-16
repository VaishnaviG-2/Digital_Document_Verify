# Certificate Verification System

## Overview

This system implements a two-rule verification process for certificate authenticity. **Both rules must be satisfied** for a certificate to be considered valid.

## Verification Rules

### RULE 1: Name Matching (MANDATORY)

**Purpose:** Verify that the name on the certificate matches the expected name from the system.

**Matching Logic:**
- **Flexible matching** - handles variations in name order and format
- **Case insensitive** - "Vaishnavi G" matches "vaishnavi g"
- **Order independent** - "Vaishnavi G" matches "G Vaishnavi"
- **Token-based** - "V G Vaishnavi" matches "Vaishnavi"
- **Fuzzy matching** - handles minor typos and OCR errors
- **Initial support** - "A B C" matches "ABC"

**Examples that PASS:**
```
✅ "Vaishnavi G" = "G Vaishnavi"
✅ "V G Vaishnavi" = "Vaishnavi"
✅ "vaishnavi g" = "Vaishnavi G"
✅ "John Doe" = "Jon Doe" (fuzzy match)
✅ "Raj Kumar" = "Rajesh Kumar" (similar names)
```

**Examples that FAIL:**
```
❌ "John Doe" ≠ "Alice Smith" (completely different)
❌ Empty names
```

**Threshold:** Score ≥ 0.4 (40% match) with at least one core name token matching

---

### RULE 2: Authenticity Markers (ANY ONE IS ENOUGH)

**Purpose:** Verify the certificate contains at least one authenticity marker.

**Required Markers (at least ONE):**
1. **QR Code** - Scannable QR code on certificate
2. **Logo** - Institutional logo or emblem
3. **Seal/Stamp** - Official seal or stamp (circular shapes)
4. **Serial Number** - Unique certificate identifier

**Detection Methods:**
- **QR Code:** OpenCV QR detection with multi-pass preprocessing
- **Logo:** Color region detection using HSV color space
- **Seal:** Circular shape detection using Hough Circle Transform
- **Serial Number:** OCR pattern matching for common serial formats

**Examples that PASS:**
```
✅ Certificate with QR Code only
✅ Certificate with Logo only
✅ Certificate with Seal only
✅ Certificate with Serial Number only
✅ Certificate with multiple markers
```

**Examples that FAIL:**
```
❌ Certificate with no markers
```

---

## Final Decision Logic

```
┌─────────────────────────────────────────────────────────┐
│                CERTIFICATE VERIFICATION                 │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  RULE 1: Name Match?                                    │
│     ├─ YES ──┐                                          │
│     └─ NO ───┼──▶ ❌ INVALID (Name mismatch)           │
│              │                                          │
│  RULE 2: Has Marker?                                    │
│     ├─ YES ──┼──▶ ✅ VALID                              │
│     └─ NO ───┼──▶ ❌ INVALID (No markers)              │
│              │                                          │
└─────────────────────────────────────────────────────────┘

BOTH RULES MUST PASS → VALID
EITHER RULE FAILS → INVALID
```

---

## Usage

### Basic Usage

```python
from documents.certificate_verifier import verify_certificate, get_verification_summary

# Verify a certificate
result = verify_certificate(
    system_name="Vaishnavi G",
    detected_text="Certificate text with Vaishnavi G",
    file_path="path/to/certificate.pdf"
)

# Print detailed report
print(get_verification_summary(result))

# Check result
if result['valid']:
    print(f"✅ Certificate is VALID (Confidence: {result['confidence']})")
else:
    print(f"❌ Certificate is INVALID: {result['summary']}")
```

### Check Only Rule 1 (Name Matching)

```python
from documents.certificate_verifier import rule1_verify_name

result = rule1_verify_name(
    system_name="Vaishnavi G",
    detected_text="G Vaishnavi"
)

print(f"Match: {result['passed']}")
print(f"Score: {result['score']:.2f}")
print(f"Details: {result['details']}")
```

### Check Only Rule 2 (Authenticity Markers)

```python
from documents.certificate_verifier import rule2_verify_authenticity_markers

result = rule2_verify_authenticity_markers("path/to/certificate.pdf")

print(f"QR Code: {result['qr_detected']}")
print(f"Logo: {result['logo_detected']}")
print(f"Seal: {result['seal_detected']}")
print(f"Serial Number: {result['serial_detected']}")
print(f"Rule 2 Passed: {result['passed']}")
```

---

## Integration with Django Views

The verification module is already integrated into `views.py`:

```python
# In upload_document view
from .certificate_verifier import rule2_verify_authenticity_markers

# Rule 2: Check authenticity markers
authenticity_check = rule2_verify_authenticity_markers(document.file.path)

if not authenticity_check['passed']:
    error_msg = (
        "Document validation failed: No authenticity markers detected. "
        "Certificate must have at least ONE of the following: "
        "QR Code, Logo, Seal/Stamp, or Serial Number."
    )
    messages.error(request, error_msg)
    document.delete()
    return redirect("upload_document")

# Rule 1: Name matching (handled in form validation)
# Both rules pass → Document saved
```

---

## Return Value Structure

### verify_certificate() Returns:

```python
{
    'valid': bool,                    # True if BOTH rules pass
    'rule1_passed': bool,             # Name matching result
    'rule2_passed': bool,             # Authenticity markers result
    'name_verification': {            # Rule 1 details
        'passed': bool,
        'score': float,               # 0.0 to 1.0
        'details': str,
        'system_tokens': list,
        'detected_tokens': list
    },
    'authenticity_verification': {    # Rule 2 details
        'passed': bool,
        'qr_detected': bool,
        'logo_detected': bool,
        'seal_detected': bool,
        'serial_detected': bool,
        'detected_markers': list,
        'details': list
    },
    'summary': str,                   # Human-readable summary
    'confidence': str                 # 'low', 'medium', or 'high'
}
```

---

## Confidence Levels

- **HIGH:** Multiple markers (≥2) + Name score ≥ 0.7
- **MEDIUM:** Single marker + Name score ≥ 0.5
- **LOW:** Valid but lower confidence scores

---

## Test Results

Run the test suite:
```bash
python test_verifier.py
```

**Current Test Results:**
- Rule 1 (Name Matching): 12/13 tests passed (92.3%)
- Rule 2 (Authenticity): Tested with actual files
- Combined Verification: Logic verified

---

## Dependencies

- `opencv-python` - For image processing and QR detection
- `pytesseract` - For OCR text extraction
- `pdf2image` - For PDF to image conversion
- `numpy` - For numerical operations
- `difflib` - For fuzzy string matching (built-in)

---

## File Structure

```
Digital_Document/Digital_Document/Digital_Project/
├── documents/
│   ├── certificate_verifier.py    # Main verification module
│   ├── name_matcher.py            # Name matching utilities
│   ├── logo_seal_detector.py      # Logo/seal detection
│   ├── qr_detector.py             # QR code detection
│   ├── certificate_detector.py    # Certificate type detection
│   └── views.py                   # Django views (integration)
├── test_verifier.py               # Test suite
└── CERTIFICATE_VERIFICATION_README.md  # This file
```

---

## Examples

### Example 1: Valid Certificate
```
Input:
  System Name: "Vaishnavi G"
  Detected Text: "This certifies that G Vaishnavi..."
  File: certificate_with_qr.pdf

Result:
  ✅ VALID
  Rule 1: PASSED (Score: 1.0)
  Rule 2: PASSED (QR Code detected)
  Confidence: HIGH
```

### Example 2: Invalid - Name Mismatch
```
Input:
  System Name: "Vaishnavi G"
  Detected Text: "This certifies that John Doe..."
  File: certificate_with_logo.pdf

Result:
  ❌ INVALID
  Rule 1: FAILED (Name mismatch)
  Rule 2: PASSED (Logo detected)
  Reason: Name mismatch
```

### Example 3: Invalid - No Markers
```
Input:
  System Name: "Vaishnavi G"
  Detected Text: "This certifies that Vaishnavi G..."
  File: plain_certificate.pdf

Result:
  ❌ INVALID
  Rule 1: PASSED (Score: 1.0)
  Rule 2: FAILED (No markers detected)
  Reason: No authenticity markers
```

---

## Notes

1. **Flexible Matching:** The system is intentionally lenient to handle OCR errors and name variations
2. **Multiple Markers:** Having more markers increases confidence but one is sufficient
3. **Admin Review:** Documents with single marker and lower confidence may need admin review
4. **Error Handling:** All detection functions have try-catch blocks for robustness

---

## Support

For issues or questions about the verification system, refer to the test suite (`test_verifier.py`) for examples of expected behavior.
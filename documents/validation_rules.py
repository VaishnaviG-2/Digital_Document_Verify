import re

def validate_academic(ocr_text):
    """Validate academic certificate rules."""
    results = []
    
    # Register Number / Roll No
    reg_patterns = [
        r'permanent[\s]*register[\s]*(?:no|number)[\s\.]*[:\-]?[\s]*([A-Z0-9]{6,15})',
        r'register[\s]*(?:no|number)[\s\.]*[:\-]?[\s]*([A-Z0-9]{6,15})',
        r'reg[\s\.]*no[\s\.]*[:\-]?[\s]*([A-Z0-9]{6,15})',
        r'roll[\s\.]*(?:no|number)?[\s\.]*[:\-]?[\s]*([A-Z0-9]{6,15})',
        r'enrollment[\s\.]*(?:no|number)?[\s\.]*[:\-]?[\s]*([A-Z0-9]{6,15})',
        r'பதிவு[\s]*எண்[\s\.]*[:\-]?[\s]*(\d{6,15})' # Tamil "Register Number"
    ]
    reg_found = False
    # Use whitespace normalization for multi-line support
    normalized_text = ' '.join(ocr_text.split())
    for p in reg_patterns:
        match = re.search(p, normalized_text, re.IGNORECASE)
        if match:
            results.append({'check': 'Register Number', 'status': 'FOUND', 'note': f"Detected: {match.group(1)}"})
            reg_found = True
            break
    if not reg_found:
        results.append({'check': 'Register Number', 'status': 'NOT FOUND', 'note': "Could not locate student register number."})

    # Institution Name
    inst_keywords = [
        'university', 'college', 'school', 'institute', 'academy', 'board',
        'higher secondary', 'hr sec', 'tamilnadu', 'tamil nadu', 'examinations'
    ]
    inst_found = any(k in ocr_text.lower() for k in inst_keywords)
    if inst_found:
        # Check for specific school names if possible
        results.append({'check': 'Institution Name', 'status': 'PASSED', 'note': "Educational institution identified (Board/School keyword)."})
    else:
        results.append({'check': 'Institution Name', 'status': 'CHECK', 'note': "Unknown institution / issuer."})

    # Year of Completion
    # Look for patterns like "MAY 2021" or just "2021"
    year_match = re.search(r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)?[\s.]*\b(19|20)\d{2}\b', ocr_text, re.IGNORECASE)
    if year_match:
        results.append({'check': 'Graduation Year', 'status': 'FOUND', 'note': f"Year {year_match.group(0).strip().upper()} detected."})
    else:
        results.append({'check': 'Graduation Year', 'status': 'NOT FOUND', 'note': "Completion year missing or unclear."})

    return results

def validate_government(ocr_text):
    """Validate government document rules."""
    results = []
    
    # Emblem/Logo check description
    # No longer adding PENDING row here as main verifier has 'LOGO Detection' row.
    return results

def validate_participation(ocr_text):
    """Validate participation certificate rules."""
    results = []
    
    # Event Name
    event_keywords = ['workshop', 'seminar', 'hackathon', 'competition', 'event', 'cultural', 'symposium', 'conclave']
    event_found = any(k in ocr_text.lower() for k in event_keywords)
    if event_found:
        results.append({'check': 'Event Identification', 'status': 'PASSED', 'note': "Recognized event keywords found."})
    else:
        results.append({'check': 'Event Identification', 'status': 'CHECK', 'note': "Specific event context missing."})
    
    # "Successfully" completion
    success_keywords = ['successfully', 'participated', 'completed', 'contributed', 'achieved']
    success_found = any(k in ocr_text.lower() for k in success_keywords)
    if success_found:
        results.append({'check': 'Completion Statement', 'status': 'PASSED', 'note': "Standard completion/participation statement found."})
    else:
        results.append({'check': 'Completion Statement', 'status': 'FAILED', 'note': "Missing standard participation statement."})

    return results

def validate_professional(ocr_text):
    """Validate professional certification rules."""
    results = []
    
    # Certificate ID
    id_patterns = [
        r'cert(?:ificate)?[\s-]?id[:\s]*([A-Z0-9\-]{5,})',
        r'verify[\s]*at[:\s]*([a-z0-9\./\-]{10,})',
        r'credential[\s-]?id[:\s]*([A-Z0-9]{5,})',
        r'roll[\s\.]*(?:[nm][o0]|number)?[\s\.]*[:\-]?[\s]*([A-Z0-9\-]{6,15})',
        r'\b(?:serial|certificate|cert|registration|reg|enrollment|register)\b[\s\.]*(?:[nm][o0]|number|id|num)[\s\.\:]*[:\-\#]?\s*((?:[A-Z0-9\-]\s*){5,})',
        r'\b(?:serial|registration|enrollment)\b[\s\.]*[:\#]\s*((?:[A-Z0-9\-]\s*){5,})',
        r'\b(?:Ref|Id|No|Sl\.?\s*No)\.?\s*[\:\.]\s*((?:[A-Z0-9\-]\s*){5,})'
    ]
    id_found = False
    for p in id_patterns:
        match = re.search(p, ocr_text, re.IGNORECASE)
        if match:
            results.append({'check': 'Credential ID', 'status': 'FOUND', 'note': f"ID {match.group(1)} detected."})
            id_found = True
            break
    if not id_found:
        results.append({'check': 'Credential ID', 'status': 'NOT FOUND', 'note': "Unique certification ID not found."})

    # Course Name
    course_keywords = ['course', 'specialization', 'pathway', 'certification', 'training', 'bootcamp']
    course_found = any(k in ocr_text.lower() for k in course_keywords)
    if course_found:
        results.append({'check': 'Course Identification', 'status': 'PASSED', 'note': "Course details identified."})
    else:
        results.append({'check': 'Course Identification', 'status': 'CHECK', 'note': "Course name or subject not detected."})

    return results

def validate_employment(ocr_text):
    """Validate employment document rules."""
    results = []
    
    # Designation
    designation_keywords = ['engineer', 'manager', 'analyst', 'developer', 'intern', 'assistant', 'lead', 'director', 'trainee']
    designation_found = any(k in ocr_text.lower() for k in designation_keywords)
    if designation_found:
        results.append({'check': 'Job Designation', 'status': 'PASSED', 'note': "Job role/title identified."})
    else:
        results.append({'check': 'Job Designation', 'status': 'NOT FOUND', 'note': "Could not identify employee designation."})

    # Dates
    date_found = re.search(r'\b(\d{1,2}[\s/-]\d{1,2}[\s/-]\d{2,4})\b', ocr_text)
    if date_found:
        results.append({'check': 'Issue Date', 'status': 'FOUND', 'note': f"Date {date_found.group(1)} detected."})
    else:
        results.append({'check': 'Issue Date', 'status': 'NOT FOUND', 'note': "Document date missing."})

    return results

def get_category_rules(category, ocr_text):
    """Get specific rules for a category."""
    if category == 'academic':
        return validate_academic(ocr_text)
    elif category == 'government':
        return validate_government(ocr_text)
    elif category == 'participation':
        return validate_participation(ocr_text)
    elif category == 'professional':
        return validate_professional(ocr_text)
    elif category == 'employment':
        return validate_employment(ocr_text)
    else:
        return []

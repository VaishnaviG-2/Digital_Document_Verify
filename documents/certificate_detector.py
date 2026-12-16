
CATEGORIES = {
    'academic': [
        'marksheet', 'sslc', 'hsc', 'diploma', 'degree', 'provisional', 
        'transfer certificate', 'graduation', 'university', 'college', 
        'school', 'board', 'examination', 'result', '10th', '12th', 'semester',
        'tamil nadu', 'tamilnadu', 'state board', 'higher secondary'
    ],
    'government': [
        'aadhaar', 'pan card', 'birth certificate', 'community', 'caste', 
        'income', 'domicile', 'driving license', 'passport', 'india', 
        'election commission', 'identity', 'unique identification', 'income tax'
    ],
    'participation': [
        'participation', 'sports', 'cultural', 'workshop', 'seminar', 
        'internship', 'project completion', 'nss', 'ncc', 'achievement', 
        'certificate of participation', 'appreciation', 'volunteering'
    ],
    'professional': [
        'online course', 'technical certification', 'programming', 
        'skill development', 'language certification', 'coursera', 'udemy', 
        'edx', 'oracle', 'microsoft', 'google', 'aws', 'certificate of completion',
        'nptel', 'swayam', 'certification', 'skill india', 'course', 'training'
    ],
    'employment': [
        'offer letter', 'experience certificate', 'relieving letter', 
        'salary slip', 'appointment letter', 'employee', 'designation', 
        'company', 'hired', 'ctc', 'resignation'
    ]
}

def detect_certificate(ocr_text):
    """Check if the document is a certificate/official document at all."""
    if not ocr_text:
        return False

    text = ocr_text.lower()
    
    # Check if ANY category keyword exists
    for category, keywords in CATEGORIES.items():
        for word in keywords:
            if word in text:
                return True

    # Generic keywords
    common_fragments = ["cert", "ificat", "intern", "award", "degree", "participat", "ident", "elect", "commiss"]
    if any(frag in text for frag in common_fragments):
        return True

    return False

def detect_document_category(ocr_text):
    """Detect the specific category based on keyword frequency."""
    if not ocr_text:
        return 'other'

    text = ocr_text.lower()
    scores = {cat: 0 for cat in CATEGORIES.keys()}

    for category, keywords in CATEGORIES.items():
        # Specific check for TN Board
        if category == 'academic' and 'state board of school examinations' in text:
            scores[category] += 5
            
        for word in keywords:
            if word in text:
                # Give more weight to specific phrases
                if ' ' in word:
                    scores[category] += 2
                else:
                    scores[category] += 1

    # Get category with highest score
    max_score = 0
    best_category = 'other'
    
    for category, score in scores.items():
        if score > max_score:
            max_score = score
            best_category = category

    return best_category

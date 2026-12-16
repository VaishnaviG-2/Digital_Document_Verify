import re
import unicodedata

# Comprehensive Tamil to English mapping for phonetic matching
TAMIL_TO_ENG_MAP = {
    'அ': 'a', 'ஆ': 'aa', 'இ': 'i', 'ஈ': 'ee', 'உ': 'u', 'ஊ': 'uu',
    'எ': 'e', 'ஏ': 'ee', 'ஐ': 'ai', 'ஒ': 'o', 'ஓ': 'oo', 'ஔ': 'au',
    'க': 'ka', 'ங': 'nga', 'ச': 'sa', 'ஞ': 'nya', 'ட': 'ta', 'ண': 'na',
    'த': 'tha', 'ந': 'na', 'ப': 'pa', 'ம': 'ma', 'ய': 'ya', 'ர': 'ra',
    'ல': 'la', 'வ': 'va', 'ழ': 'zha', 'ள': 'la', 'ற': 'ra', 'ன': 'na',
    'ஜ': 'ja', 'ஷ': 'sha', 'ஸ': 'sa', 'ஹ': 'ha', 'க்ஷ': 'ksha',
    'ா': 'a', 'ி': 'i', 'ீ': 'ee', 'ு': 'u', 'ூ': 'uu', 'ெ': 'e', 'ே': 'ee', 'ை': 'ai', 'ொ': 'o', 'ோ': 'oo', 'ௌ': 'au',
    '்': '', 'ஃ': 'h'
}

VOWEL_MARKERS = ['ா', 'ி', 'ீ', 'ு', 'ூ', 'ெ', 'ே', 'ை', 'ொ', 'ோ', 'ௌ', '்']

def transliterate_tamil(text):
    """Phonetically transliterates Tamil text to English for comparison."""
    if not any('\u0B80' <= c <= '\u0BFF' for c in text):
        return text
        
    res = ""
    for char in text:
        if char in VOWEL_MARKERS:
            # Replace inherent 'a' with the specific vowel sound or remove it for pulli
            if res.endswith('a'):
                res = res[:-1]
            if char in TAMIL_TO_ENG_MAP and TAMIL_TO_ENG_MAP[char]:
                res += TAMIL_TO_ENG_MAP[char]
        elif char in TAMIL_TO_ENG_MAP:
            res += TAMIL_TO_ENG_MAP[char]
        else:
            res += char
    return res

def levenshtein_distance(s1, s2):
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j+1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]

def normalize_name(name):
    if not name:
        return []
    # Standardize to NFKD for comparison
    normalized = unicodedata.normalize('NFKD', str(name))
    # Preserve Tamil characters (\u0B80-\u0BFF) while cleaning noise
    clean_text = re.sub(r'[^a-zA-Z0-9\s\u0B80-\u0BFF]', ' ', normalized, flags=re.UNICODE).lower()
    return [t for t in clean_text.split() if t]

def compare_names(system_name, detected_text):
    """
    Advanced character-density matching for mangled/fragmented OCR text.
    Handles script fonts and Tamil-English cross-language matching.
    """
    from difflib import SequenceMatcher
    
    # Pre-process: Transliterate Tamil tokens in the detected text
    # This allows comparing "Vaishnavi" with "வைஷ்ணவி"
    system_tokens = normalize_name(system_name)
    raw_ocr_clean = re.sub(r'[^a-z0-9\u0B80-\u0BFF]', '', str(detected_text).lower(), flags=re.UNICODE)
    
    # Transliterate raw OCR for character density fallback
    raw_ocr_translit = transliterate_tamil(raw_ocr_clean)
    
    if not system_tokens or (not raw_ocr_clean and not raw_ocr_translit):
        return "Name Mismatch"

    total_tokens = len(system_tokens)
    matched_weight = 0.0
    
    # Get original OCR tokens and their transliterated versions
    ocr_tokens_raw = normalize_name(detected_text)
    ocr_tokens = []
    for t in ocr_tokens_raw:
        ocr_tokens.append(t)
        trans = transliterate_tamil(t)
        if trans != t:
            ocr_tokens.append(trans)

    for s_token in system_tokens:
        best_token_score = 0.0
        
        # 1. Exact or Fuzzy Token Match
        for t_token in ocr_tokens:
            if s_token == t_token:
                best_token_score = 1.0
                break
            if len(s_token) > 2 and len(t_token) > 2:
                ratio = SequenceMatcher(None, s_token, t_token).ratio()
                if ratio >= 0.7:
                    best_token_score = max(best_token_score, ratio * 0.95)

        # 2. Sliding Window Character Density Match (Original and Transliterated)
        if best_token_score < 1.0 and len(s_token) > 2:
            target_ocr = raw_ocr_translit if re.search(r'[a-z]', s_token) else raw_ocr_clean
            
            if s_token in target_ocr:
                best_token_score = max(best_token_score, 0.95)
            else:
                # Search for character clusters in a small window
                win_size = len(s_token) + 6
                for i in range(len(target_ocr) - win_size + 1):
                    sub = target_ocr[i:i+win_size]
                    sm = SequenceMatcher(None, s_token, sub)
                    matching_chars = sum(block.size for block in sm.get_matching_blocks())
                    coverage = matching_chars / len(s_token)
                    
                    if coverage >= 0.85: 
                        score = coverage * 0.9
                        best_token_score = max(best_token_score, score)
                        if best_token_score >= 0.8: break

        # 3. Handle Initials
        if len(s_token) <= 2:
            if s_token in raw_ocr_translit or any(s_token == t[:len(s_token)] for t in ocr_tokens):
                best_token_score = max(best_token_score, 1.0)

        matched_weight += min(1.0, best_token_score)

    # Final Decision
    final_score = matched_weight / total_tokens
    
    if final_score >= 0.5:
        core_tokens = [t for t in system_tokens if len(t) > 3]
        if core_tokens:
            core_pass = False
            for ct in core_tokens:
                if ct in raw_ocr_translit:
                    core_pass = True
                    break
                # Windowed core check
                win_size = len(ct) + 10
                target_ocr = raw_ocr_translit if re.search(r'[a-z]', ct) else raw_ocr_clean
                
                if len(target_ocr) <= win_size:
                    if sum(block.size for block in SequenceMatcher(None, ct, target_ocr).get_matching_blocks()) / len(ct) >= 0.4:
                        core_pass = True
                else:
                    for i in range(len(target_ocr) - win_size + 1):
                        sub = target_ocr[i:i+win_size]
                        if sum(block.size for block in SequenceMatcher(None, ct, sub).get_matching_blocks()) / len(ct) >= 0.4:
                            core_pass = True
                            break
                if core_pass: break
            
            if not core_pass:
                return "Name Mismatch"
        
def get_name_match_ratio(system_name, detected_text):
    """Returns the match ratio (0.0 to 1.0) and the combined text used for matching."""
    from difflib import SequenceMatcher
    system_tokens = normalize_name(system_name)
    raw_ocr_clean = re.sub(r'[^a-z0-9\u0B80-\u0BFF]', '', str(detected_text).lower(), flags=re.UNICODE)
    raw_ocr_translit = transliterate_tamil(raw_ocr_clean)
    
    if not system_tokens or (not raw_ocr_clean and not raw_ocr_translit):
        return 0.0, "Mismatch"

    total_tokens = len(system_tokens)
    matched_weight = 0.0
    
    ocr_tokens_raw = normalize_name(detected_text)
    ocr_tokens = []
    for t in ocr_tokens_raw:
        ocr_tokens.append(t)
        trans = transliterate_tamil(t)
        if trans != t: ocr_tokens.append(trans)

    for s_token in system_tokens:
        best_token_score = 0.0
        for t_token in ocr_tokens:
            if s_token == t_token:
                best_token_score = 1.0
                break
            if len(s_token) > 2 and len(t_token) > 2:
                ratio = SequenceMatcher(None, s_token, t_token).ratio()
                if ratio >= 0.7:
                    best_token_score = max(best_token_score, ratio * 0.95)

        if best_token_score < 1.0 and len(s_token) > 2:
            target_ocr = raw_ocr_translit if re.search(r'[a-z]', s_token) else raw_ocr_clean
            if s_token in target_ocr:
                best_token_score = max(best_token_score, 0.95)
            else:
                win_size = len(s_token) + 6
                for i in range(len(target_ocr) - win_size + 1):
                    sub = target_ocr[i:i+win_size]
                    if sum(block.size for block in SequenceMatcher(None, s_token, sub).get_matching_blocks()) / len(s_token) >= 0.85:
                        best_token_score = max(best_token_score, 0.8)
                        break

        if len(s_token) <= 2:
            if s_token in raw_ocr_translit or any(s_token == t[:len(s_token)] for t in ocr_tokens):
                best_token_score = max(best_token_score, 1.0)
        matched_weight += min(1.0, best_token_score)

    final_score = matched_weight / total_tokens
    
    # Core token validation (must match at least one 4+ char token)
    if final_score >= 0.4:
        core_tokens = [t for t in system_tokens if len(t) > 3]
        if core_tokens:
            core_pass = False
            for ct in core_tokens:
                target_ocr = raw_ocr_translit if re.search(r'[a-z]', ct) else raw_ocr_clean
                if ct in target_ocr:
                    core_pass = True; break
                win_size = len(ct) + 8
                if any(sum(block.size for block in SequenceMatcher(None, ct, target_ocr[i:i+win_size]).get_matching_blocks()) / len(ct) >= 0.4 
                       for i in range(len(target_ocr) - win_size + 1)):
                    core_pass = True; break
            if not core_pass: return 0.1, "Core name mismatch"
            
    return final_score, "Match"

def compare_names(system_name, detected_text):
    ratio, _ = get_name_match_ratio(system_name, detected_text)
    return "Name Match" if ratio >= 0.5 else "Name Mismatch"


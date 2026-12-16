import sys
import os

# Add the project path to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from documents.name_matcher import get_name_match_ratio, transliterate_tamil

def test_cross_language():
    print("Testing Tamil ↔ English Transliteration and Matching...")
    
    test_cases = [
        ("Vaishnavi", "வைஷ்ணவி", 0.9, "Should match phonetically"),
        ("Vaishnavi G", "வைஷ்ணவி", 0.7, "Should match partially"),
        ("Sunder Pichai", "சுந்தர் பிச்சை", 0.9, "Common name match"),
        ("John Doe", "சுந்தர் பிச்சை", 0.2, "Completely different name"),
        ("vaishnavi", "vaishnavi", 1.0, "English exact match"),
        ("வைஷ்ணவி", "வைஷ்ணவி", 1.0, "Tamil exact match"),
    ]
    
    for sys_name, ocr_text, min_expected, note in test_cases:
        ratio, match_note = get_name_match_ratio(sys_name, ocr_text)
        status = "PASSED" if ratio >= min_expected else "FAILED"
        print(f"[{status}] '{sys_name}' ↔ '{ocr_text}' | Ratio: {ratio:.2f} | Expected >= {min_expected} | Note: {note}")
        
    # Test transliteration directly
    sample = "வைஷ்ணவி"
    trans = transliterate_tamil(sample)
    print(f"\nTransliteration test: '{sample}' -> '{trans}'")

if __name__ == "__main__":
    test_cross_language()

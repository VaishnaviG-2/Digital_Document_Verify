"""
Test script for Certificate Verification Module
Demonstrates the two-rule verification system
"""

import os
import sys

# Add the documents directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'documents'))

from documents.certificate_verifier import (
    rule1_verify_name,
    rule2_verify_authenticity_markers,
    verify_certificate,
    get_verification_summary,
    normalize_name
)


def test_rule1_name_matching():
    """Test Rule 1: Flexible name matching"""
    print("\n" + "=" * 70)
    print("TESTING RULE 1: FLEXIBLE NAME MATCHING")
    print("=" * 70)
    
    test_cases = [
        # (system_name, detected_text, expected_result, description)
        ("Vaishnavi G", "Vaishnavi G", True, "Exact match"),
        ("Vaishnavi G", "G Vaishnavi", True, "Order reversed"),
        ("V G Vaishnavi", "Vaishnavi", True, "Multiple tokens vs single"),
        ("Vaishnavi G", "vaishnavi g", True, "Case insensitive"),
        ("VAISHNAVI G", "vaishnavi g", True, "All caps vs lowercase"),
        ("Vaishnavi G", "Vaishnavi Gupta", True, "Partial match with extra"),
        ("John Doe", "Jon Doe", True, "Fuzzy match (typo)"),
        ("John Doe", "Jane Doe", False, "Different first name"),
        ("John Doe", "Alice Smith", False, "Completely different names"),
        ("Raj Kumar", "Rajesh Kumar", True, "Similar names"),
        ("A B C", "ABC", True, "Initials without spaces"),
        ("", "Vaishnavi", False, "Empty system name"),
        ("Vaishnavi", "", False, "Empty detected text"),
    ]
    
    passed = 0
    failed = 0
    
    for system_name, detected_text, expected, description in test_cases:
        result = rule1_verify_name(system_name, detected_text)
        actual = result['passed']
        
        status = "✅ PASS" if actual == expected else "❌ FAIL"
        if actual == expected:
            passed += 1
        else:
            failed += 1
        
        print(f"\n{status}: {description}")
        print(f"  System name: '{system_name}'")
        print(f"  Detected text: '{detected_text}'")
        print(f"  Expected: {expected}, Got: {actual}")
        print(f"  Score: {result['score']:.2f}")
        print(f"  Details: {result['details']}")
    
    print(f"\n{'=' * 70}")
    print(f"Rule 1 Results: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print(f"{'=' * 70}")
    
    return passed, failed


def test_rule2_authenticity():
    """Test Rule 2: Authenticity markers detection"""
    print("\n" + "=" * 70)
    print("TESTING RULE 2: AUTHENTICITY MARKERS DETECTION")
    print("=" * 70)
    
    # Note: These tests would require actual certificate files
    # For demonstration, we'll show the expected behavior
    
    print("\nRule 2 requires at least ONE of the following:")
    print("  - QR Code")
    print("  - Logo")
    print("  - Seal/Stamp")
    print("  - Serial Number")
    
    print("\nExample scenarios:")
    print("  ✅ Certificate with QR Code only -> PASS")
    print("  ✅ Certificate with Logo only -> PASS")
    print("  ✅ Certificate with Seal only -> PASS")
    print("  ✅ Certificate with Serial Number only -> PASS")
    print("  ✅ Certificate with QR Code + Logo -> PASS")
    print("  ❌ Certificate with none of the above -> FAIL")
    
    print("\nTo test with actual files, use:")
    print("  result = rule2_verify_authenticity_markers('path/to/certificate.pdf')")
    
    return 0, 0


def test_combined_verification():
    """Test combined verification with both rules"""
    print("\n" + "=" * 70)
    print("TESTING COMBINED VERIFICATION (RULE 1 + RULE 2)")
    print("=" * 70)
    
    print("\nVerification Logic:")
    print("  RULE 1 (MANDATORY): Name must match (flexible matching)")
    print("  RULE 2 (ANY ONE IS ENOUGH): QR Code, Logo, Seal, or Serial Number")
    print("  RESULT: BOTH rules must pass for certificate to be VALID")
    
    print("\n\nScenarios:")
    print("\n1. Name matches + Has authenticity marker:")
    print("   -> ✅ VALID (High confidence)")
    
    print("\n2. Name matches + No authenticity marker:")
    print("   -> ❌ INVALID (Rule 2 failed)")
    
    print("\n3. Name doesn't match + Has authenticity marker:")
    print("   -> ❌ INVALID (Rule 1 failed)")
    
    print("\n4. Name doesn't match + No authenticity marker:")
    print("   -> ❌ INVALID (Both rules failed)")
    
    print("\n\nTo test with actual files, use:")
    print("  result = verify_certificate(")
    print("      system_name='Vaishnavi G',")
    print("      detected_text='Certificate text with Vaishnavi G',")
    print("      file_path='path/to/certificate.pdf'")
    print("  )")
    print("  print(get_verification_summary(result))")
    
    return 0, 0


def test_name_normalization():
    """Test name normalization function"""
    print("\n" + "=" * 70)
    print("TESTING NAME NORMALIZATION")
    print("=" * 70)
    
    test_cases = [
        ("Vaishnavi G", ['vaishnavi', 'g']),
        ("VAISHNAVI G", ['vaishnavi', 'g']),
        ("V. G. Vaishnavi", ['v', 'g', 'vaishnavi']),
        ("Vaishnavi-G", ['vaishnavi', 'g']),
        ("  Vaishnavi   G  ", ['vaishnavi', 'g']),
        ("", []),
    ]
    
    for input_name, expected in test_cases:
        result = normalize_name(input_name)
        status = "✅" if result == expected else "❌"
        print(f"\n{status} Input: '{input_name}'")
        print(f"   Expected: {expected}")
        print(f"   Got: {result}")


def demonstrate_usage():
    """Demonstrate how to use the verification module"""
    print("\n" + "=" * 70)
    print("USAGE DEMONSTRATION")
    print("=" * 70)
    
    print("""
# Import the verification module
from documents.certificate_verifier import (
    verify_certificate,
    rule1_verify_name,
    rule2_verify_authenticity_markers,
    get_verification_summary
)

# Example 1: Verify a certificate
result = verify_certificate(
    system_name="Vaishnavi G",
    detected_text="This is to certify that Vaishnavi G has successfully completed...",
    file_path="path/to/certificate.pdf"
)

# Get human-readable summary
print(get_verification_summary(result))

# Check individual results
if result['valid']:
    print("Certificate is VALID!")
    print(f"Confidence: {result['confidence']}")
else:
    print("Certificate is INVALID!")
    print(f"Reason: {result['summary']}")

# Example 2: Check only Rule 1 (Name matching)
name_result = rule1_verify_name(
    system_name="Vaishnavi G",
    detected_text="G Vaishnavi"
)
print(f"Name match: {name_result['passed']}")
print(f"Score: {name_result['score']}")

# Example 3: Check only Rule 2 (Authenticity markers)
auth_result = rule2_verify_authenticity_markers("path/to/certificate.pdf")
print(f"Has QR Code: {auth_result['qr_detected']}")
print(f"Has Logo: {auth_result['logo_detected']}")
print(f"Has Seal: {auth_result['seal_detected']}")
print(f"Has Serial: {auth_result['serial_detected']}")
print(f"Rule 2 Passed: {auth_result['passed']}")
""")


def main():
    """Run all tests"""
    print("\n" + "=" * 70)
    print("CERTIFICATE VERIFICATION MODULE - TEST SUITE")
    print("=" * 70)
    print("\nThis module implements a two-rule verification system:")
    print("  RULE 1 (MANDATORY): Name must match (flexible matching)")
    print("  RULE 2 (ANY ONE IS ENOUGH): QR Code, Logo, Seal, or Serial Number")
    print("  RESULT: Both rules must pass for certificate to be VALID")
    
    # Run tests
    test_name_normalization()
    r1_passed, r1_failed = test_rule1_name_matching()
    r2_passed, r2_failed = test_rule2_authenticity()
    test_combined_verification()
    demonstrate_usage()
    
    # Final summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    print(f"Rule 1 (Name Matching): {r1_passed} passed, {r1_failed} failed")
    print(f"Rule 2 (Authenticity): {r2_passed} passed, {r2_failed} failed")
    print(f"Total: {r1_passed + r2_passed} passed, {r1_failed + r2_failed} failed")
    print("=" * 70)


if __name__ == "__main__":
    main()
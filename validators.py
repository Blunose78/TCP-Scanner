"""
Validators Module - Ingot Scanner (Industrial Standard)
------------------------------------------------------
This module handles the mathematical and structural validation of industrial 
assets, specifically focused on ISO 6346 Shipping Container standards.

ISO 6346 Algorithm:
1. Map initial 4 letters (Owner Code + Category) to numeric values (avoiding 11, 22, 33).
2. Map next 6 digits directly.
3. Apply weighted sum: Digit[i] * 2^i.
4. Check Digit = Sum % 11 (mod 11). If rem is 10, check digit is 0.
"""

def calculate_check_digit(container_num):
    """
    Performs the ISO 6346 weighted sum calculation to find the 11th digit.
    
    Args:
        container_num (str): 10 characters (4 letters, 6 digits).
        
    Returns:
        int: The expected check digit (0-9).
    """
    # Mapping for ISO 6346: A=10, B=12... (skipping multiples of 11)
    # This prevents the check digit from always being 0 or 1 for certain ranges.
    map_chars = {
        'A': 10, 'B': 12, 'C': 13, 'D': 14, 'E': 15, 'F': 16, 'G': 17, 'H': 18, 'I': 19,
        'J': 20, 'K': 21, 'L': 23, 'M': 24, 'N': 25, 'O': 26, 'P': 27, 'Q': 28, 'R': 29,
        'S': 30, 'T': 31, 'U': 32, 'V': 34, 'W': 35, 'X': 36, 'Y': 37, 'Z': 38
    }
    
    total_sum = 0
    # Step: Multiply each mapped value by 2 to the power of its position index
    for i in range(10):
        char = container_num[i]
        val = int(char) if char.isdigit() else map_chars.get(char, 0)
        total_sum += val * (2 ** i)
    
    # ISO 6346 Specific Modulo
    remainder = total_sum % 11
    return remainder % 10

def verify_container_number(container_id):
    """
    Validates a full 11-character container number against international standards.
    
    Args:
        container_id (str): Raw string provided by the operator.
        
    Returns:
        tuple: (bool is_valid, str error_message_or_none)
    """
    if not container_id:
        return False, "CONTAINER NUMBER REQUIRED"
        
    # Standardize: Force uppercase and remove whitespace
    clean_id = container_id.upper().strip()
    
    # 1. Basic length requirement
    if len(clean_id) != 11:
        return False, "INVALID CONTAINER NUMBER"
    
    # 2. Structural requirement: 4 letters + 6 digits
    if not clean_id[:4].isalpha():
        # Tag the first 4 as alpha (Owner + Category)
        return False, "INVALID CONTAINER NUMBER"
    if not clean_id[4:10].isdigit():
        # Tag the 6 numeric serials
        return False, "INVALID CONTAINER NUMBER"
    
    # 3. Check Digit verification
    expected = calculate_check_digit(clean_id[:10])
    try:
        actual = int(clean_id[10])
    except (ValueError, IndexError):
        return False, "INVALID CONTAINER NUMBER"
        
    if actual != expected:
        return False, "INVALID CONTAINER NUMBER"
        
    return True, None

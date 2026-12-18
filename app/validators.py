import re
from typing import Optional, Tuple


def validate_full_name(value: Optional[str]) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Validate user full name.
    Returns: (is_valid, cleaned_value, error_message)
    """
    if not value or not isinstance(value, str):
        return False, None, "Full name cannot be empty. Please enter your full name."

    cleaned = " ".join(value.strip().split())
    if len(cleaned) < 2:
        return False, None, "Full name must be at least 2 characters long. Please try again."

    if len(cleaned) > 100:
        return False, None, "Full name is too long (maximum 100 characters). Please try again."

    # Avoid purely numerical or symbol names
    if not any(char.isalpha() for char in cleaned):
        return False, None, "Full name must contain at least one letter. Please try again."

    return True, cleaned, None


def validate_email(value: Optional[str]) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Validate email address format and normalize to lowercase.
    Returns: (is_valid, cleaned_value, error_message)
    """
    if not value or not isinstance(value, str):
        return False, None, "Email address cannot be empty. Please enter your email."

    cleaned = value.strip().lower()

    # Standard RFC-5322 compliant practical regex
    email_regex = r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$"
    if not re.match(email_regex, cleaned):
        return False, None, "Invalid email format. Please provide a valid email (e.g. name@example.com)."

    if len(cleaned) > 120:
        return False, None, "Email is too long. Please provide a valid email address."

    return True, cleaned, None


def validate_phone(value: Optional[str]) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Validate phone number with international format support.
    Returns: (is_valid, cleaned_value, error_message)
    """
    if not value or not isinstance(value, str):
        return False, None, "Phone number cannot be empty. Please enter your phone number."

    cleaned = value.strip()
    
    # Strip spaces, hyphens, and brackets for digit counting
    digits_only = re.sub(r"[\s\-\(\)]", "", cleaned)

    # Check for optional leading + followed by 7 to 15 digits (ITU-T E.164 standard)
    phone_regex = r"^\+?[0-9]{7,15}$"
    if not re.match(phone_regex, digits_only):
        return (
            False,
            None,
            "Invalid phone number. Please enter a valid number (e.g. 9876543210 or +1234567890).",
        )

    return True, cleaned, None


def validate_city(value: Optional[str]) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Validate city name.
    Returns: (is_valid, cleaned_value, error_message)
    """
    if not value or not isinstance(value, str):
        return False, None, "City name cannot be empty. Please enter your city."

    cleaned = " ".join(value.strip().split())
    if len(cleaned) < 2:
        return False, None, "City name must be at least 2 characters long. Please try again."

    if len(cleaned) > 100:
        return False, None, "City name is too long. Please try again."

    if not any(char.isalpha() for char in cleaned):
        return False, None, "City name must contain letters. Please try again."

    return True, cleaned, None


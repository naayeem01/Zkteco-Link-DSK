import re
from datetime import datetime
from typing import Any, Optional


def validate_ip(ip: str) -> bool:
    """Validate IP address"""
    pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
    if not re.match(pattern, ip):
        return False
    parts = ip.split('.')
    return all(0 <= int(part) <= 255 for part in parts)


def validate_port(port: Any) -> bool:
    """Validate port number"""
    try:
        port_int = int(port)
        return 1 <= port_int <= 65535
    except:
        return False


def validate_url(url: str) -> bool:
    """Validate URL format"""
    pattern = r'^https?://[^\s/$.?#].[^\s]*$'
    return bool(re.match(pattern, url))


def validate_email(email: str) -> bool:
    """Validate email address"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_phone(phone: str) -> bool:
    """Validate phone number (basic)"""
    # Remove any non-digit characters except +
    cleaned = re.sub(r'[^\d+]', '', phone)
    return len(cleaned) >= 7 and len(cleaned) <= 20


def validate_employee_id(emp_id: str) -> tuple[bool, str]:
    """Validate employee ID and return error message if invalid"""
    if not emp_id or not emp_id.strip():
        return False, "Employee ID is required"
    if len(emp_id) > 100:
        return False, "Employee ID is too long (max 100 characters)"
    if not re.match(r'^[a-zA-Z0-9_-]+$', emp_id):
        return False, "Employee ID can only contain letters, numbers, underscore, and hyphen"
    return True, ""


def validate_name(name: str) -> tuple[bool, str]:
    """Validate employee name"""
    if not name or not name.strip():
        return False, "Name is required"
    if len(name) > 255:
        return False, "Name is too long (max 255 characters)"
    return True, ""


def validate_datetime(dt_str: str, format: str = '%Y-%m-%d %H:%M:%S') -> tuple[bool, str, Optional[datetime]]:
    """Validate datetime string and return parsed datetime"""
    try:
        dt = datetime.strptime(dt_str, format)
        return True, "", dt
    except ValueError as e:
        return False, str(e), None


def sanitize_string(value: str, max_length: int = None, allow_none: bool = False) -> Optional[str]:
    """Sanitize string input"""
    if value is None:
        return None if allow_none else ''

    value = str(value).strip()
    if max_length and len(value) > max_length:
        value = value[:max_length]
    return value


def sanitize_integer(value: Any, min_val: int = None, max_val: int = None, default: int = 0) -> int:
    """Sanitize integer input"""
    try:
        val = int(value)
        if min_val is not None and val < min_val:
            return min_val
        if max_val is not None and val > max_val:
            return max_val
        return val
    except:
        return default


def sanitize_boolean(value: Any, default: bool = False) -> bool:
    """Sanitize boolean input"""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in ('true', 'yes', '1', 'on')
    return default if value is None else bool(value)


def validate_card_number(card: str) -> tuple[bool, str]:
    """Validate RFID card number"""
    if not card:
        return True, ""  # Card number is optional

    cleaned = re.sub(r'[^\dA-Fa-f]', '', card)
    if not cleaned:
        return False, "Card number must contain hex digits or numbers"

    if len(cleaned) > 20:
        return False, "Card number is too long"

    return True, ""


def validate_photo_size(size_bytes: int, max_size_kb: int = 100) -> bool:
    """Validate photo file size"""
    max_bytes = max_size_kb * 1024
    return size_bytes <= max_bytes


def truncate_string(text: str, max_len: int, suffix: str = '...') -> str:
    """Truncate string with suffix if too long"""
    if len(text) <= max_len:
        return text
    return text[:max_len - len(suffix)] + suffix

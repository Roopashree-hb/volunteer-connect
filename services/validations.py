
import re

from datetime import date, datetime

from email_validator import (
    validate_email,
    EmailNotValidError
)


def validate_full_name(name):

    if not name or len(name.strip()) < 2:
        return "Please enter a valid full name."

    if len(name) > 100:
        return "Full name cannot exceed 100 characters."

    if any(char.isdigit() for char in name):
        return "Full name cannot contain numbers."

    return None


def validate_email_address(email):

    try:
        result = validate_email(
            email,
            check_deliverability=False
        )

        normalized_email = result.normalized.lower()

        if len(normalized_email) > 150:
            return None, "Email address is too long."

        return normalized_email, None

    except EmailNotValidError:
        return None, "Please enter a valid email address."


def validate_phone(phone):

    if not re.fullmatch(r"\+?[0-9]{10,15}", phone):
        return "Enter a valid phone number with 10 to 15 digits."

    return None


def validate_password(password, confirm_password):

    if len(password) < 8:
        return "Password must contain at least 8 characters."

    if len(password) > 128:
        return "Password cannot exceed 128 characters."

    if not re.search(r"[A-Z]", password):
        return "Password must contain an uppercase letter."

    if not re.search(r"[a-z]", password):
        return "Password must contain a lowercase letter."

    if not re.search(r"[0-9]", password):
        return "Password must contain a number."

    if not re.search(r"[^A-Za-z0-9\s]", password):
        return "Password must contain a special character."

    if password != confirm_password:
        return "Passwords do not match."

    return None


def validate_date_of_birth(dob):

    try:
        birth_date = date.fromisoformat(dob)

        if birth_date >= date.today():
            return None, "Enter a valid past date of birth."

        return birth_date, None

    except (ValueError, TypeError):
        return None, "Please enter a valid date of birth."


def validate_address(address):

    if len(address.strip()) < 5:
        return "Please enter a valid address."

    if len(address) > 500:
        return "Address cannot exceed 500 characters."

    return None


def validate_availability(day, start, end):

    valid_days = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday"
    ]

    if day not in valid_days:
        return None, None, "Invalid availability day."

    try:
        start_time = datetime.strptime(
            start, "%H:%M"
        ).time()

        end_time = datetime.strptime(
            end, "%H:%M"
        ).time()

        if end_time <= start_time:
            return (
                None,
                None,
                "End time must be after start time."
            )

        return start_time, end_time, None

    except (ValueError, TypeError):
        return None, None, "Enter valid availability timings."


import re
from datetime import date, datetime
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]

SUPPORTED_GENDERS = {"Male", "Female", "Other"}

SUPPORTED_COUNTRIES = {
    "India",
    "Germany",
    "United States",
    "United Kingdom",
    "Canada",
}

SUPPORTED_SKILLS = {
    "Python",
    "Java",
    "JavaScript",
    "SQL",
}

REQUIRED_FIELDS = {
    "registration_id",
    "full_name",
    "email",
    "phone",
    "dob",
    "gender",
    "country",
    "skills",
    "address",
    "resume",
    "terms",
}

def resolve_document_path(document_path: str | Path) -> Path:
    """Resolve a document path relative to the project root."""
    path = Path(document_path)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    return path.resolve()


def validate_registration(data: dict[str, Any]) -> list[str]:
    """
    Validate a registration record.

    Returns:
        A list containing validation error messages.
        An empty list indicates valid data.
    """
    errors = []

    # Check required fields
    missing_fields = REQUIRED_FIELDS - data.keys()

    for field in sorted(missing_fields):
        errors.append(f"Missing required field: {field}")

    if missing_fields:
        return errors

    # Registration ID
    if not isinstance(data["registration_id"], str) or not data["registration_id"].strip():
        errors.append("Registration ID cannot be empty.")

    # Full name
    full_name = data["full_name"]

    if not isinstance(full_name, str) or len(full_name.strip()) < 3:
        errors.append("Full name must contain at least 3 characters.")

    # Email
    email = data["email"]

    email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

    if not isinstance(email, str) or not re.fullmatch(email_pattern, email):
        errors.append("Invalid email address.")

    # Phone
    phone = data["phone"]

    if not isinstance(phone, str) or not re.fullmatch(r"\d{10}", phone):
        errors.append("Phone number must contain exactly 10 digits.")

    # Date of birth
    dob = data["dob"]

    try:
        if not isinstance(dob, str):
            raise ValueError("Invalid date type.")

        birth_date = datetime.strptime(dob,"%Y-%m-%d",).date()

        if birth_date >= date.today():
            errors.append("Date of birth must be in the past.")

    except ValueError:
        errors.append("Date of birth must use YYYY-MM-DD format.")

    # Gender
    gender = data["gender"]

    if (
        not isinstance(gender, str)
        or gender not in SUPPORTED_GENDERS
    ):
        errors.append("Invalid gender selection.")

    # Country
    country = data["country"]

    if (
        not isinstance(country, str)
        or country not in SUPPORTED_COUNTRIES
    ):
        errors.append("Unsupported country.")

    # Skills
    skills = data["skills"]

    if not isinstance(skills, list) or not skills:
        errors.append("At least one skill must be selected.")

    elif any(
        not isinstance(skill, str)
        or skill not in SUPPORTED_SKILLS
        for skill in skills
    ):
        errors.append("One or more skills are unsupported.")

    # Address
    address = data["address"]

    if not isinstance(address, str) or not address.strip():
        errors.append("Address cannot be empty.")

    # Resume
    resume = data["resume"]

    if not isinstance(resume, str) or not resume.strip():
        errors.append("Resume path cannot be empty.")

    else:
        try:
            resume_path = resolve_document_path(resume)

            if not resume_path.is_file():
                errors.append("Resume file does not exist.")

            elif resume_path.suffix.lower() != ".pdf":
                errors.append("Resume must be a PDF file.")

        except (OSError, RuntimeError, ValueError):
            errors.append("Invalid resume file path.")

    # Terms and conditions
    if data["terms"] is not True:
        errors.append("Terms and conditions must be accepted.")

    return errors

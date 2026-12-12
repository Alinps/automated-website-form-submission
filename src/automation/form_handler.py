
from collections.abc import Mapping
from typing import Any

from playwright.sync_api import Error as PlaywrightError, Page


class FormInteractionError(Exception):
    """Raised when an interaction with the registration form fails."""


class FormHandler:
    """Handle interactions with the employee registration form."""

    TEXT_FIELD_LABELS = {
        "registration_id": "Registration ID",
        "full_name": "Full Name",
        "email": "Email Address",
        "phone": "Phone Number",
        "dob": "Date of Birth",
        "address": "Address",
    }

    def __init__(self, page: Page) -> None:
        """Initialize the handler with an active Playwright page."""
        self.page = page

    def fill_text_fields(self, registration: Mapping[str, Any],) -> None:
        """
        Fill all text-based registration fields.

        Args:
            registration: A registration record containing the
                required text field values.

        Raises:
            ValueError: If required fields are missing or invalid.
            FormInteractionError: If Playwright cannot fill a field.
        """
        missing_fields = [
            field
            for field in self.TEXT_FIELD_LABELS
            if field not in registration
        ]

        if missing_fields:
            raise ValueError("Registration data is missing fields: " + ", ".join(missing_fields))

        for field_name, label in self.TEXT_FIELD_LABELS.items():
            value = registration[field_name]

            if not isinstance(value, str) or not value.strip():

                raise ValueError(f"Invalid value for registration field: {field_name}")

            try:
                self.page.get_by_label(label, exact=True).fill(value)

            except PlaywrightError as exc:

                raise FormInteractionError(f"Unable to fill registration field: {field_name}") from exc

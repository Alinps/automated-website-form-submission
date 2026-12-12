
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

    SUPPORTED_GENDERS = {"Male", "Female", "Other"}

    SUPPORTED_COUNTRIES = {
        "India",
        "Germany",
        "United States",
        "United Kingdom",
        "Canada",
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
    

    def select_gender(self, gender: str) -> None:
        """
        Select and verify the gender radio button.

        Raises:
            ValueError: If the gender is unsupported.
            FormInteractionError: If browser interaction fails.
        """
        if not isinstance(gender, str) or gender not in self.SUPPORTED_GENDERS:
            raise ValueError(f"Unsupported gender: {gender}")

        try:
            gender_locator = self.page.get_by_label(gender,exact=True,)

            gender_locator.check()

            if not gender_locator.is_checked():
                raise FormInteractionError(f"Gender selection could not be verified: {gender}")

        except PlaywrightError as exc:
            raise FormInteractionError(f"Unable to select gender: {gender}") from exc

    def select_country(self, country: str) -> None:
        """
        Select and verify a country from the dropdown.

        Raises:
            ValueError: If the country is unsupported.
            FormInteractionError: If browser interaction fails.
        """
        if (
            not isinstance(country, str)
            or country not in self.SUPPORTED_COUNTRIES
        ):
            raise ValueError(f"Unsupported country: {country}")

        try:
            country_locator = self.page.get_by_label("Country",exact=True,)

            country_locator.select_option(value=country)

            selected_country = country_locator.input_value()

            if selected_country != country:
                raise FormInteractionError(f"Country selection could not be verified: {country}")

        except PlaywrightError as exc:
            raise FormInteractionError(f"Unable to select country: {country}") from exc


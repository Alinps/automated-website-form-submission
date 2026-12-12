
from collections.abc import Mapping, Sequence
from typing import Any

from playwright.sync_api import Error as PlaywrightError, Page

from pathlib import Path

from src.utils.validators import resolve_document_path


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

    SUPPORTED_SKILLS = {
        "Python",
        "Java",
        "JavaScript",
        "SQL",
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

    

    def select_skills(self, skills: Sequence[str]) -> None:
        """ 
        Select the requested technical skills.

        Existing selections are synchronized with the supplied list.

        Args:
            skills: A sequence of supported technical skills.

        Raises:
            ValueError: If skills contain unsupported or invalid values.
            FormInteractionError: If browser interaction fails.
        """
        if isinstance(skills, (str, bytes)) or not isinstance(
            skills, Sequence
        ):
            raise ValueError(
                "Skills must be provided as a sequence of strings."
            )

        if any(
            not isinstance(skill, str) or not skill.strip()
            for skill in skills
        ):
            raise ValueError(
                "Every skill must be a non-empty string."
            )

        requested_skills = set(skills)

        unsupported_skills = requested_skills - self.SUPPORTED_SKILLS

        if unsupported_skills:
            raise ValueError(
                "Unsupported skills: "
                + ", ".join(sorted(unsupported_skills))
            )

        try:
            for skill in self.SUPPORTED_SKILLS:
                locator = self.page.get_by_label(
                    skill,
                    exact=True,
                )

                if skill in requested_skills:
                    locator.check()
                else:
                    locator.uncheck()

                if locator.is_checked() != (
                    skill in requested_skills
                ):
                    raise FormInteractionError(
                        f"Unable to verify skill selection: {skill}"
                    )

        except PlaywrightError as exc:
            raise FormInteractionError(
                "Unable to update technical skill selections."
            ) from exc

    def accept_terms(self) -> None:
        """
        Accept and verify the terms and conditions checkbox.

        Raises:
            FormInteractionError: If the checkbox cannot be selected.
        """
        try:
            terms_locator = self.page.get_by_label(
                "I agree to the terms and conditions.",
                exact=True,
            )

            terms_locator.check()

            if not terms_locator.is_checked():
                raise FormInteractionError(
                    "Terms acceptance could not be verified."
                )

        except PlaywrightError as exc:
            raise FormInteractionError(
                "Unable to accept the terms and conditions."
            ) from exc




    def fill_registration_form(self, registration: Mapping[str, Any],) -> None:
        """Fill all supported registration form fields."""

        self.fill_text_fields(registration)
        self.select_gender(registration["gender"])
        self.select_country(registration["country"])
        self.select_skills(registration["skills"])
        self.accept_terms()
        self.upload_resume(registration["resume"])


    def upload_resume(self, document_path: str | Path) -> None:
        """
        Upload a PDF resume through the registration form.

        Args:
            document_path: Absolute or project-relative PDF path.

        Raises:
            ValueError: If the path is invalid or the file is not a PDF.
            FormInteractionError: If the browser upload fails.
        """
        if not isinstance(document_path, (str, Path)):
            raise ValueError("Resume path must be a string or Path object.")

        if isinstance(document_path, str) and not document_path.strip():
            raise ValueError("Resume path cannot be empty.")

        try:
            resolved_path = resolve_document_path(document_path)

            if not resolved_path.is_file():
                raise ValueError(
                    f"Resume file does not exist or is not a file: {resolved_path}"
                )

            if resolved_path.suffix.lower() != ".pdf":
                raise ValueError("Resume must be a PDF file.")

        except (OSError, RuntimeError) as exc:
            raise ValueError(f"Invalid resume file path: {document_path}") from exc

        try:
            resume_locator = self.page.locator("#resume")

            resume_locator.set_input_files(str(resolved_path))

            selected_value = resume_locator.input_value()
            selected_filename = selected_value.replace("\\", "/").rsplit("/", 1)[-1]

            if selected_filename != resolved_path.name:
                raise FormInteractionError(
                    "Resume upload could not be verified."
                )

        except PlaywrightError as exc:
            raise FormInteractionError(
                "Unable to upload the resume."
            ) from exc
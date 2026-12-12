
import pytest

from src.automation.submission_verifier import (
    SubmissionError,
    SubmissionVerifier,
)


def prepare_valid_registration(page):
    """Fill the minimum valid form fields for submission testing."""

    page.get_by_label("Registration ID", exact=True).fill("REG001")
    page.get_by_label("Full Name", exact=True).fill("John Smith")
    page.get_by_label("Email Address", exact=True).fill("john@example.com")
    page.get_by_label("Phone Number", exact=True).fill("9876543210")
    page.get_by_label("Date of Birth", exact=True).fill("1998-05-15")

    page.get_by_label("Male", exact=True).check()
    page.get_by_label("Country", exact=True).select_option("India")

    page.get_by_label("Python", exact=True).check()
    page.get_by_label("JavaScript", exact=True).check()

    page.get_by_label("Address", exact=True).fill("Kochi, Kerala")

    # Create a temporary PDF and select it.
    # The fixture will be provided by the test.


def test_submit_and_verify_successfully(registration_page, sample_pdf):
    """Verify successful registration submission."""

    prepare_valid_registration(registration_page)

    registration_page.locator("#resume").set_input_files(
        str(sample_pdf)
    )

    registration_page.get_by_label(
        "I agree to the terms and conditions.",
        exact=True,
    ).check()

    verifier = SubmissionVerifier(registration_page)

    confirmation = verifier.submit_and_verify("REG001")

    assert "Registration ID: REG001." in confirmation
    assert "John Smith" in confirmation
    assert "Python, JavaScript" in confirmation


def test_submit_form_successfully(registration_page, sample_pdf):
    """Verify that the submit button can be clicked."""

    prepare_valid_registration(registration_page)

    registration_page.locator("#resume").set_input_files(
        str(sample_pdf)
    )

    registration_page.get_by_label(
        "I agree to the terms and conditions.",
        exact=True,
    ).check()

    verifier = SubmissionVerifier(registration_page)

    verifier.submit_form()

    registration_page.locator("#successMessage").wait_for(
        state="visible"
    )


def test_verify_success_rejects_incorrect_registration_id(
    registration_page,
    sample_pdf,
):
    """Verify that an incorrect registration ID is rejected."""

    prepare_valid_registration(registration_page)

    registration_page.locator("#resume").set_input_files(
        str(sample_pdf)
    )

    registration_page.get_by_label(
        "I agree to the terms and conditions.",
        exact=True,
    ).check()

    verifier = SubmissionVerifier(registration_page)

    verifier.submit_form()

    with pytest.raises(
        SubmissionError,
        match="does not match",
    ):
        verifier.verify_success("REG999")


def test_verify_success_rejects_empty_registration_id(
    registration_page,
):
    """Verify that an empty expected registration ID is rejected."""

    verifier = SubmissionVerifier(registration_page)

    with pytest.raises(ValueError, match="non-empty string"):
        verifier.verify_success("")


@pytest.mark.parametrize(
    "invalid_registration_id",
    [None, 123, [], {}],
)
def test_verify_success_rejects_invalid_registration_id_type(
    registration_page,
    invalid_registration_id,
):
    """Verify that unsupported registration ID types are rejected."""

    verifier = SubmissionVerifier(registration_page)

    with pytest.raises(ValueError, match="non-empty string"):
        verifier.verify_success(invalid_registration_id)


def test_submit_form_rejects_missing_button(registration_page):
    """Verify error handling when the submit button is missing."""

    registration_page.locator("#submitBtn").evaluate(
        "(element) => element.remove()"
    )

    verifier = SubmissionVerifier(registration_page)

    with pytest.raises(
        SubmissionError,
        match="Unable to submit",
    ):
        verifier.submit_form()


def test_verify_success_rejects_missing_confirmation(
    registration_page,
):
    """Verify that missing confirmation results in an error."""

    verifier = SubmissionVerifier(
        registration_page,
        timeout_ms=500,
    )

    with pytest.raises(
        SubmissionError,
        match="could not be verified",
    ):
        verifier.verify_success("REG001")


@pytest.mark.parametrize("timeout_ms", [0, -1])
def test_submission_verifier_rejects_invalid_timeout(
    registration_page,
    timeout_ms,
):
    """Verify that invalid timeout values are rejected."""

    with pytest.raises(ValueError, match="greater than zero"):
        SubmissionVerifier(registration_page, timeout_ms=timeout_ms)


#==========================================
# Reject duplicate submission attempts
#==========================================
def test_submit_form_rejects_duplicate_attempts(registration_page):
    """Verify that the same verifier cannot submit twice."""

    verifier = SubmissionVerifier(registration_page)

    verifier.submit_form()

    with pytest.raises(
        SubmissionError,
        match="already been attempted",
    ):
        verifier.submit_form()
#===============================================
# Reject verification before submission
#===============================================
def test_verify_success_rejects_unsubmitted_registration(
    registration_page,
):
    """Verify that confirmation cannot be checked before submission."""

    verifier = SubmissionVerifier(registration_page)

    with pytest.raises(
        SubmissionError,
        match="has not been submitted",
    ):
        verifier.verify_success("REG001")


#===================================================
# Reject success while the form remains visible
#===================================================

def test_verify_success_rejects_visible_registration_form(
    registration_page,
):
    """Verify that a visible form invalidates the success state."""

    verifier = SubmissionVerifier(registration_page)

    # Attempt submission. Native HTML validation prevents the
    # incomplete form from being submitted.
    verifier.submit_form()

    # Simulate an inconsistent website response:
    # success message appears, but the form remains visible.
    registration_page.locator("#successMessage").evaluate(
        """
        element => {
            element.hidden = false;
        }
        """
    )

    registration_page.locator("#confirmationText").evaluate(
        """
        element => {
            element.textContent =
                "Registration ID: REG001. Thank you, John Smith.";
        }
        """
    )

    with pytest.raises(
        SubmissionError,
        match="still visible",
    ):
        verifier.verify_success("REG001")



#====================================================
# Update the existing missing-confirmation test
#====================================================
def test_verify_success_rejects_missing_confirmation(
    registration_page,
):
    """Verify that missing confirmation results in an error."""

    verifier = SubmissionVerifier(
        registration_page,
        timeout_ms=500,
    )

    verifier.submit_form()

    with pytest.raises(
        SubmissionError,
        match="could not be verified",
    ):
        verifier.verify_success("REG001")
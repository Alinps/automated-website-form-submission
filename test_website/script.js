
const registrationForm = document.getElementById(
    "registrationForm"
);

const successMessage = document.getElementById(
    "successMessage"
);

const confirmationText = document.getElementById(
    "confirmationText"
);

registrationForm.addEventListener("submit", function (event) {

    // Prevent actual page reload
    event.preventDefault();

    // Collect form information
    const formData = new FormData(registrationForm);

    const registrationId = formData.get("registration_id");

    const fullName = formData.get("full_name");

    // Get selected skills
    const skills = formData.getAll("skills");

    // Display registration confirmation
    confirmationText.textContent =
        `Registration ID: ${registrationId}. ` +
        `Thank you, ${fullName}. ` +
        `Your selected skills: ${skills.join(", ") || "None"}.`;

    // Display success message
    successMessage.hidden = false;

    // Hide registration form after successful submission
    registrationForm.hidden = true;

});

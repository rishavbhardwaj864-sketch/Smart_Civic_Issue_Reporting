/* Global UI interactions, image upload validation/preview, and form loading states */

document.addEventListener("DOMContentLoaded", () => {
  // Enable Bootstrap tooltips if any
  const tooltipElements = document.querySelectorAll('[data-bs-toggle="tooltip"]');
  tooltipElements.forEach((el) => {
    if (window.bootstrap && bootstrap.Tooltip) {
      new bootstrap.Tooltip(el);
    }
  });

  // Image file preview & client-side 5MB/format validation on Report Issue form
  const imageInput = document.getElementById("complaintImage");
  const previewContainer = document.getElementById("imagePreviewContainer");
  const previewImg = document.getElementById("imagePreview");
  const imageErrorEl = document.getElementById("imageClientError");

  if (imageInput) {
    const allowedTypes = ["image/png", "image/jpeg", "image/webp"];
    const maxBytes = 5 * 1024 * 1024;

    imageInput.addEventListener("change", () => {
      if (imageErrorEl) {
        imageErrorEl.classList.add("d-none");
        imageErrorEl.textContent = "";
      }
      const file = imageInput.files && imageInput.files[0];
      if (!file) {
        if (previewContainer) previewContainer.classList.add("d-none");
        return;
      }

      if (!allowedTypes.includes(file.type)) {
        if (imageErrorEl) {
          imageErrorEl.textContent =
            "Unsupported format. Please select a PNG, JPG, JPEG, or WEBP image.";
          imageErrorEl.classList.remove("d-none");
        }
        imageInput.value = "";
        if (previewContainer) previewContainer.classList.add("d-none");
        return;
      }

      if (file.size > maxBytes) {
        if (imageErrorEl) {
          imageErrorEl.textContent =
            "Selected image exceeds 5 MB. Please choose a smaller image.";
          imageErrorEl.classList.remove("d-none");
        }
        imageInput.value = "";
        if (previewContainer) previewContainer.classList.add("d-none");
        return;
      }

      if (previewImg && previewContainer) {
        const reader = new FileReader();
        reader.onload = (evt) => {
          previewImg.src = evt.target.result;
          previewContainer.classList.remove("d-none");
        };
        reader.readAsDataURL(file);
      }
    });
  }

  // Loading indicator on submit for forms marked with data-loading-submit
  document.querySelectorAll("form[data-loading-submit]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!form.checkValidity()) {
        return;
      }
      // Defer slightly so other submit validators (e.g., location.js) can call preventDefault()
      setTimeout(() => {
        if (event.defaultPrevented) {
          return;
        }
        const submitBtn = form.querySelector('button[type="submit"]');
        if (submitBtn) {
          submitBtn.disabled = true;
          const loadingText = submitBtn.getAttribute("data-loading-text") || "Processing...";
          submitBtn.innerHTML = `<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>${loadingText}`;
        }
      }, 0);
    });
  });
});

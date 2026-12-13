/* India-wide Geoapify Location Autocomplete via Backend Proxy */

document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("locationInput");
  const dropdown = document.getElementById("locationDropdown");
  const latInput = document.getElementById("latitudeInput");
  const lonInput = document.getElementById("longitudeInput");
  const verifiedInput = document.getElementById("locationVerifiedInput");
  const spinner = document.getElementById("locationSpinner");
  const statusHint = document.getElementById("locationStatusHint");
  const verifiedCoordsBox = document.getElementById("verifiedCoordsBox");
  const verifiedCoordsText = document.getElementById("verifiedCoordsText");
  const form = document.getElementById("reportIssueForm");

  if (!input || !dropdown || !latInput || !lonInput || !verifiedInput) {
    return;
  }

  let debounceTimer = null;
  let activeController = null;
  let currentSuggestions = [];
  let activeIndex = -1;
  let previewMap = null;
  let previewMarker = null;

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text || "";
    return div.innerHTML;
  }

  function showPreviewPin(lat, lon, label) {
    const mapBox = document.getElementById("locationPreviewMapWrapper");
    const mapEl = document.getElementById("locationPreviewMap");
    if (!mapBox || !mapEl || typeof L === "undefined") {
      return;
    }
    mapBox.classList.remove("d-none");

    if (!previewMap) {
      previewMap = L.map(mapEl).setView([lat, lon], 15);
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "&copy; OpenStreetMap contributors",
      }).addTo(previewMap);
      previewMarker = L.marker([lat, lon]).addTo(previewMap);
    } else {
      previewMap.setView([lat, lon], 15);
      if (previewMarker) {
        previewMarker.setLatLng([lat, lon]);
      } else {
        previewMarker = L.marker([lat, lon]).addTo(previewMap);
      }
    }

    previewMarker.bindPopup(escapeHtml(label)).openPopup();
    setTimeout(() => previewMap.invalidateSize(), 120);
  }

  function clearPreviewPin() {
    const mapBox = document.getElementById("locationPreviewMapWrapper");
    if (mapBox) {
      mapBox.classList.add("d-none");
    }
  }

  function clearVerifiedSelection() {
    latInput.value = "";
    lonInput.value = "";
    verifiedInput.value = "0";
    input.classList.remove("is-valid");
    if (verifiedCoordsBox) verifiedCoordsBox.classList.add("d-none");
    if (statusHint) {
      statusHint.className = "form-text text-muted mt-1";
      statusHint.innerHTML =
        '<i class="bi bi-info-circle me-1"></i>Type at least 2 characters and select a verified suggestion from the list.';
    }
    clearPreviewPin();
  }

  function setVerifiedSelection(item) {
    input.value = item.formatted;
    latInput.value = item.lat;
    lonInput.value = item.lon;
    verifiedInput.value = "1";
    input.classList.remove("is-invalid");
    input.classList.add("is-valid");

    if (verifiedCoordsBox && verifiedCoordsText) {
      verifiedCoordsText.textContent = `${Number(item.lat).toFixed(6)}, ${Number(item.lon).toFixed(6)}`;
      verifiedCoordsBox.classList.remove("d-none");
    }
    if (statusHint) {
      statusHint.className = "form-text text-success fw-medium mt-1";
      statusHint.innerHTML =
        '<i class="bi bi-check-circle-fill me-1"></i>Verified Indian location selected with GPS coordinates.';
    }
    hideDropdown();
    showPreviewPin(item.lat, item.lon, item.formatted);
  }

  function hideDropdown() {
    dropdown.classList.remove("show");
    dropdown.innerHTML = "";
    currentSuggestions = [];
    activeIndex = -1;
  }

  function showMessageInDropdown(message, isError = false) {
    dropdown.innerHTML = `
      <div class="p-3 small ${isError ? "text-danger" : "text-muted"} d-flex align-items-center gap-2">
        <i class="bi ${isError ? "bi-exclamation-triangle-fill" : "bi-geo-alt"}"></i>
        <span>${escapeHtml(message)}</span>
      </div>`;
    dropdown.classList.add("show");
  }

  function renderSuggestions(suggestions) {
    currentSuggestions = suggestions;
    activeIndex = -1;

    if (!suggestions.length) {
      showMessageInDropdown(
        "No matching Indian locations found. Try searching a city, colony, road, or landmark."
      );
      return;
    }

    dropdown.innerHTML = suggestions
      .map((item, idx) => {
        const metaParts = [item.locality, item.city, item.state].filter(Boolean);
        const badgeText = metaParts.join(", ");
        return `
          <button type="button" class="location-suggestion-item" data-index="${idx}" role="option">
            <i class="bi bi-geo-alt-fill text-primary mt-1 flex-shrink-0"></i>
            <div class="flex-grow-1">
              <div class="location-suggestion-title">${escapeHtml(item.primary)}</div>
              <div class="location-suggestion-sub">${escapeHtml(item.formatted)}</div>
              ${
                badgeText
                  ? `<span class="badge bg-light text-secondary border mt-1">${escapeHtml(badgeText)}</span>`
                  : ""
              }
            </div>
          </button>`;
      })
      .join("");

    dropdown.querySelectorAll(".location-suggestion-item").forEach((btn) => {
      btn.addEventListener("mousedown", (e) => {
        // Use mousedown so selection fires before blur
        e.preventDefault();
        const index = Number(btn.getAttribute("data-index"));
        if (currentSuggestions[index]) {
          setVerifiedSelection(currentSuggestions[index]);
        }
      });
    });

    dropdown.classList.add("show");
  }

  async function fetchSuggestions(query) {
    if (activeController) {
      activeController.abort();
    }
    activeController = new AbortController();

    if (spinner) spinner.classList.remove("d-none");

    try {
      const response = await fetch(
        `/api/locations/autocomplete?q=${encodeURIComponent(query)}`,
        {
          method: "GET",
          headers: { Accept: "application/json" },
          signal: activeController.signal,
        }
      );
      const data = await response.json();

      if (!data.success) {
        showMessageInDropdown(
          data.error || "Unable to fetch location suggestions.",
          true
        );
        return;
      }

      renderSuggestions(data.suggestions || []);
    } catch (err) {
      if (err.name === "AbortError") {
        return;
      }
      showMessageInDropdown(
        "Network error while searching locations. Please try again.",
        true
      );
    } finally {
      if (spinner) spinner.classList.add("d-none");
    }
  }

  // Clear coordinates immediately whenever user edits the location text
  input.addEventListener("input", () => {
    clearVerifiedSelection();
    const query = input.value.trim();

    if (debounceTimer) {
      clearTimeout(debounceTimer);
    }

    if (query.length < 2) {
      hideDropdown();
      return;
    }

    debounceTimer = setTimeout(() => {
      fetchSuggestions(query);
    }, 350);
  });

  // Keyboard navigation inside dropdown
  input.addEventListener("keydown", (e) => {
    const items = dropdown.querySelectorAll(".location-suggestion-item");
    if (!items.length || !dropdown.classList.contains("show")) {
      return;
    }

    if (e.key === "ArrowDown") {
      e.preventDefault();
      activeIndex = (activeIndex + 1) % items.length;
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      activeIndex = (activeIndex - 1 + items.length) % items.length;
    } else if (e.key === "Enter" && activeIndex >= 0) {
      e.preventDefault();
      if (currentSuggestions[activeIndex]) {
        setVerifiedSelection(currentSuggestions[activeIndex]);
      }
      return;
    } else if (e.key === "Escape") {
      hideDropdown();
      return;
    } else {
      return;
    }

    items.forEach((el, idx) => {
      el.classList.toggle("active", idx === activeIndex);
    });
    if (items[activeIndex]) {
      items[activeIndex].scrollIntoView({ block: "nearest" });
    }
  });

  document.addEventListener("click", (e) => {
    if (!input.contains(e.target) && !dropdown.contains(e.target)) {
      hideDropdown();
    }
  });

  // Prevent form submission unless a Geoapify suggestion was selected
  if (form) {
    form.addEventListener("submit", (e) => {
      const hasCoords =
        verifiedInput.value === "1" &&
        latInput.value.trim() !== "" &&
        lonInput.value.trim() !== "";

      if (!hasCoords) {
        e.preventDefault();
        input.classList.add("is-invalid");
        if (statusHint) {
          statusHint.className = "form-text text-danger fw-semibold mt-1";
          statusHint.innerHTML =
            '<i class="bi bi-exclamation-circle-fill me-1"></i>Please choose an address from the India-wide suggestion dropdown before submitting.';
        }
        input.focus();
      }
    });
  }

  // If returning to form after validation error with verified coordinates, restore preview
  if (
    verifiedInput.value === "1" &&
    latInput.value.trim() !== "" &&
    lonInput.value.trim() !== ""
  ) {
    showPreviewPin(
      parseFloat(latInput.value),
      parseFloat(lonInput.value),
      input.value
    );
  }
});

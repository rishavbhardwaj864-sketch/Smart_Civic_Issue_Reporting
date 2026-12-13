/* Reusable Leaflet.js + OpenStreetMap rendering helpers */

(function (window) {
  const STATUS_COLORS = {
    Pending: "#d97706",
    "In Progress": "#0284c7",
    Resolved: "#059669",
    Closed: "#475569",
  };

  function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
  }

  function createColoredMarker(lat, lon, status) {
    const color = STATUS_COLORS[status] || "#0f4c81";
    return L.circleMarker([lat, lon], {
      radius: 10,
      fillColor: color,
      color: "#ffffff",
      weight: 2.5,
      opacity: 1,
      fillOpacity: 0.92,
    });
  }

  function buildPopupHtml(point) {
    const detailLink = point.detail_url
      ? `<a href="${escapeHtml(point.detail_url)}" class="btn btn-sm btn-primary text-white mt-2 w-100">View Details</a>`
      : "";

    return `
      <div style="min-width: 220px;">
        <div class="d-flex justify-content-between align-items-center mb-1">
          <strong class="text-primary">${escapeHtml(point.complaint_code)}</strong>
          <span class="badge bg-dark">${escapeHtml(point.status)}</span>
        </div>
        <div class="fw-semibold mb-1">${escapeHtml(point.title || "")}</div>
        <div class="small text-muted mb-1"><strong>Category:</strong> ${escapeHtml(point.category)}</div>
        <div class="small text-muted mb-1">${escapeHtml(point.address)}</div>
        ${detailLink}
      </div>`;
  }

  window.initSingleComplaintMap = function (containerId, point) {
    const container = document.getElementById(containerId);
    if (!container || typeof L === "undefined") {
      return;
    }

    if (
      !point ||
      point.latitude === null ||
      point.longitude === null ||
      point.latitude === undefined ||
      point.longitude === undefined
    ) {
      container.innerHTML = `
        <div class="h-100 d-flex flex-column align-items-center justify-content-center text-muted p-4 text-center bg-light rounded">
          <i class="bi bi-geo-alt-slash fs-1 mb-2"></i>
          <div class="fw-semibold">Map Coordinates Unavailable</div>
          <small>Latitude and longitude were not recorded for this complaint.</small>
        </div>`;
      return;
    }

    const lat = Number(point.latitude);
    const lon = Number(point.longitude);
    const map = L.map(container).setView([lat, lon], 15);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    const marker = L.marker([lat, lon]).addTo(map);
    marker.bindPopup(buildPopupHtml(point)).openPopup();
    setTimeout(() => map.invalidateSize(), 150);
  };

  window.initComplaintsMap = function (containerId, points) {
    const container = document.getElementById(containerId);
    if (!container || typeof L === "undefined") {
      return;
    }

    // Center across India by default [22.9734, 78.6569]
    const map = L.map(container).setView([22.9734, 78.6569], 5);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: "&copy; OpenStreetMap contributors",
    }).addTo(map);

    const validPoints = (points || []).filter(
      (p) => p.latitude !== null && p.longitude !== null
    );

    if (!validPoints.length) {
      return;
    }

    const bounds = [];
    validPoints.forEach((point) => {
      const lat = Number(point.latitude);
      const lon = Number(point.longitude);
      bounds.push([lat, lon]);

      const marker = createColoredMarker(lat, lon, point.status).addTo(map);
      marker.bindPopup(buildPopupHtml(point));
    });

    if (bounds.length === 1) {
      map.setView(bounds[0], 14);
    } else {
      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 15 });
    }
    setTimeout(() => map.invalidateSize(), 150);
  };
})(window);

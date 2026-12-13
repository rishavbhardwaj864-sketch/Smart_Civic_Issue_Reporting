"""Geoapify Geocoding API integration for India-wide location autocomplete."""

import requests
from flask import current_app


def _is_api_key_configured(api_key: str) -> bool:
    """Return True if a non-placeholder Geoapify API key is configured."""
    if not api_key:
        return False
    placeholder_values = {"your_api_key_here", "your-geoapify-api-key", "changeme"}
    return api_key.strip().lower() not in placeholder_values


def search_india_locations(query: str, limit: int = 7) -> dict:
    """
    Query the Geoapify Autocomplete API restricted to India (countrycode:in).

    Returns a dictionary:
    {
        "success": bool,
        "configured": bool,
        "suggestions": [...],
        "error": str | None
    }
    """
    cleaned_query = (query or "").strip()
    if len(cleaned_query) < 2:
        return {
            "success": True,
            "configured": True,
            "suggestions": [],
            "error": None,
        }

    api_key = current_app.config.get("GEOAPIFY_API_KEY", "")
    if not _is_api_key_configured(api_key):
        return {
            "success": False,
            "configured": False,
            "suggestions": [],
            "error": (
                "Geoapify API key is not configured. Please add your valid "
                "GEOAPIFY_API_KEY in the .env file to enable India-wide location search."
            ),
        }

    url = current_app.config.get(
        "GEOAPIFY_AUTOCOMPLETE_URL",
        "https://api.geoapify.com/v1/geocode/autocomplete",
    )
    params = {
        "text": cleaned_query,
        "filter": "countrycode:in",
        "limit": limit,
        "lang": "en",
        "apiKey": api_key,
    }

    try:
        response = requests.get(url, params=params, timeout=6)
    except requests.Timeout:
        return {
            "success": False,
            "configured": True,
            "suggestions": [],
            "error": "Location search timed out. Please check your internet connection and try again.",
        }
    except requests.RequestException:
        return {
            "success": False,
            "configured": True,
            "suggestions": [],
            "error": "Unable to connect to the location service. Please try again shortly.",
        }

    if response.status_code in (401, 403):
        return {
            "success": False,
            "configured": False,
            "suggestions": [],
            "error": "Geoapify API key was rejected (401/403). Please verify GEOAPIFY_API_KEY in .env.",
        }

    if response.status_code == 429:
        return {
            "success": False,
            "configured": True,
            "suggestions": [],
            "error": "Location search rate limit reached. Please wait a moment and try again.",
        }

    if not response.ok:
        return {
            "success": False,
            "configured": True,
            "suggestions": [],
            "error": f"Location service returned an error (HTTP {response.status_code}).",
        }

    try:
        payload = response.json()
    except ValueError:
        return {
            "success": False,
            "configured": True,
            "suggestions": [],
            "error": "Received an invalid response from the location service.",
        }

    features = payload.get("features") or []
    suggestions = []
    seen_labels = set()

    for feature in features:
        props = feature.get("properties") or {}
        geometry = feature.get("geometry") or {}
        coords = geometry.get("coordinates") or []

        lon = props.get("lon")
        lat = props.get("lat")
        if (lat is None or lon is None) and len(coords) >= 2:
            lon, lat = coords[0], coords[1]

        formatted = props.get("formatted") or ""
        if not formatted or lat is None or lon is None:
            continue

        normalized_key = (formatted.lower(), round(float(lat), 5), round(float(lon), 5))
        if normalized_key in seen_labels:
            continue
        seen_labels.add(normalized_key)

        locality = (
            props.get("suburb")
            or props.get("neighbourhood")
            or props.get("district")
            or props.get("county")
            or ""
        )
        city = props.get("city") or props.get("town") or props.get("village") or ""
        state = props.get("state") or ""
        street = props.get("street") or ""
        postcode = props.get("postcode") or ""

        primary_name = (
            props.get("name")
            or props.get("address_line1")
            or street
            or locality
            or city
            or formatted
        )

        suggestions.append(
            {
                "place_id": props.get("place_id") or "",
                "primary": primary_name,
                "formatted": formatted,
                "street": street,
                "locality": locality,
                "city": city,
                "state": state,
                "postcode": postcode,
                "lat": float(lat),
                "lon": float(lon),
            }
        )

    return {
        "success": True,
        "configured": True,
        "suggestions": suggestions,
        "error": None,
    }

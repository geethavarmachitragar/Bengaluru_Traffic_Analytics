"""Mapillary Graph API v4 integration for real street-level road imagery."""

import os
import requests

MAPILLARY_GRAPH_URL = "https://graph.mapillary.com/images"


def fetch_street_imagery(lat: float, lng: float, radius_deg: float = 0.003, limit: int = 8) -> dict:
    """
    Query Mapillary Graph API v4 for street-level images near (lat, lng).
    Never substitutes ordinary map tiles when imagery or token is unavailable.
    """
    token = os.environ.get("MAPILLARY_ACCESS_TOKEN", "").strip()
    mapillary_web_url = f"https://www.mapillary.com/app/?lat={lat}&lng={lng}&z=17"

    if not token:
        return {
            "status": "token_missing",
            "message": (
                "Mapillary API access token (MAPILLARY_ACCESS_TOKEN) is not configured. "
                "Set MAPILLARY_ACCESS_TOKEN in your environment to load live street-level imagery."
            ),
            "mapillary_web_url": mapillary_web_url,
            "images": [],
        }

    bbox = f"{lng - radius_deg},{lat - radius_deg},{lng + radius_deg},{lat + radius_deg}"
    params = {
        "access_token": token,
        "fields": "id,thumb_1024_url,thumb_2048_url,captured_at,compass_angle,geometry",
        "bbox": bbox,
        "limit": limit,
    }

    try:
        resp = requests.get(MAPILLARY_GRAPH_URL, params=params, timeout=10)
        if resp.status_code != 200:
            return {
                "status": "api_error",
                "message": f"Mapillary API returned HTTP {resp.status_code}. Verify your MAPILLARY_ACCESS_TOKEN.",
                "mapillary_web_url": mapillary_web_url,
                "images": [],
            }

        payload = resp.json()
        raw_images = payload.get("data", [])
        if not raw_images:
            return {
                "status": "no_imagery",
                "message": "No street-level Mapillary imagery found within this intersection's bounding box.",
                "mapillary_web_url": mapillary_web_url,
                "images": [],
            }

        images = []
        for item in raw_images:
            images.append({
                "id": item.get("id"),
                "thumb_1024_url": item.get("thumb_1024_url"),
                "thumb_2048_url": item.get("thumb_2048_url"),
                "captured_at": item.get("captured_at"),
                "compass_angle": item.get("compass_angle"),
                "coordinates": item.get("geometry", {}).get("coordinates"),
            })

        return {
            "status": "ok",
            "message": f"Found {len(images)} street-level images from Mapillary.",
            "mapillary_web_url": mapillary_web_url,
            "images": images,
        }
    except requests.RequestException as exc:
        return {
            "status": "network_error",
            "message": f"Unable to reach Mapillary API: {exc}",
            "mapillary_web_url": mapillary_web_url,
            "images": [],
        }

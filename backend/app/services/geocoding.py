import urllib.request
import urllib.parse
import json
import logging
from typing import Optional, Tuple

logger = logging.getLogger("geocoding")

def geocode_address_sync(address: str) -> Optional[Tuple[float, float]]:
    """
    Geocodes a typed address string to (latitude, longitude) using OpenStreetMap Nominatim API.
    Adheres to Nominatim Usage Policy by including a descriptive User-Agent.
    Returns (lat, lng) tuple or None if unresolvable.
    """
    if not address or not address.strip():
        return None

    encoded_query = urllib.parse.quote(address.strip())
    url = f"https://nominatim.openstreetmap.org/search?q={encoded_query}&format=json&limit=1"

    headers = {
        "User-Agent": "LifelineBloodDonorNetwork/1.0 (emergency-donor-dispatch@lifelinebloodnet.org)"
    }

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            if response.status == 200:
                data = json.loads(response.read().decode("utf-8"))
                if data and len(data) > 0:
                    lat = float(data[0]["lat"])
                    lon = float(data[0]["lon"])
                    return lat, lon
    except Exception as e:
        logger.warning(f"Nominatim geocoding failed for address '{address}': {e}")

    return None

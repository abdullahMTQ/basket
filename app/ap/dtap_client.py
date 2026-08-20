import requests
from datetime import datetime
from urllib.parse import quote, unquote, urlsplit, urlunsplit

DATABASE_URL = "https://zendtap-12ee6-default-rtdb.firebaseio.com"
ANNOUNCEMENTS_URL = DATABASE_URL + "/dtap/announcements.json"
STORAGE_BASE = "https://firebasestorage.googleapis.com/v0/b/zendtap-12ee6.firebasestorage.app/o"
TIMEOUT = 5


def fetch_announcements():
    """Download all announcements from DTAP (read-only).
    Returns dict {announcement_id: data}. Raises on network failure."""
    response = requests.get(ANNOUNCEMENTS_URL, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json() or {}


def _normalize_image_url(url):
    """Normalize any Firebase Storage reference to a working download URL.
    Handles full http(s) URLs (fixing un-encoded object paths that cause
    400 Bad Request), gs:// URLs, and plain storage paths."""
    if url.startswith("gs://"):
        parts = url[len("gs://"):].split("/", 1)
        path = parts[1] if len(parts) == 2 else ""
        return f"{STORAGE_BASE}/{quote(path, safe='')}?alt=media"

    if not url.startswith(("http://", "https://")):
        return f"{STORAGE_BASE}/{quote(url, safe='')}?alt=media"

    if "firebasestorage.googleapis.com" in url and "/o/" in url:
        scheme, netloc, path, query, fragment = urlsplit(url)
        prefix, _, object_part = path.partition("/o/")
        object_part = quote(unquote(object_part), safe="")
        new_path = f"{prefix}/o/{object_part}"
        if not query:
            query = "alt=media"
        return urlunsplit((scheme, netloc, new_path, query, fragment))

    return url


def fetch_image_bytes(url):
    """Download raw image bytes. Raises on failure."""
    response = requests.get(_normalize_image_url(url), timeout=TIMEOUT)
    response.raise_for_status()
    return response.content


def as_list(value):
    """Firebase may return arrays as dicts. Normalize to a list of strings."""
    if isinstance(value, list):
        return [v for v in value if isinstance(v, str)]
    if isinstance(value, dict):
        return [v for _, v in sorted(value.items()) if isinstance(v, str)]
    return []


def parse_created_at(value):
    """Parse created_at (server timestamp in ms, seconds, or string)."""
    try:
        ts = float(value)
        if ts > 1e12:  # milliseconds
            ts = ts / 1000.0
        return datetime.fromtimestamp(ts)
    except Exception:
        return None

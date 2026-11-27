"""
Private temporary chart storage for GmS Stat Cloud.

Charts are stored temporarily on the server filesystem.
Access is controlled by signed tokens valid for 15 minutes.
No datasets or analysis tables are stored.
"""

import base64
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import shutil
import time
import uuid
from pathlib import Path
from tempfile import gettempdir


CHART_DIR = Path(gettempdir()) / "gms_stat_cloud_charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

CHART_TTL_SECONDS = 15 * 60

_ALLOWED_KEY = re.compile(
    r"^[0-9a-f]{32}\.(png|jpg|jpeg|tif|tiff|svg|pdf)$"
)

_ALLOWED_EXTENSIONS = {
    "png", "jpg", "jpeg", "tif", "tiff", "svg", "pdf"
}

# A configured secret is preferred. The fallback is process-local,
# so links will become invalid if the server process restarts.
_TOKEN_SECRET = os.environ.get(
    "CHART_TOKEN_SECRET", ""
).strip().encode("utf-8") or secrets.token_bytes(32)


class ChartStorageError(RuntimeError):
    pass


def _b64encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(value):
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def _sign_payload(payload):
    raw = json.dumps(
        payload, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")

    encoded = _b64encode(raw)
    signature = hmac.new(
        _TOKEN_SECRET, encoded.encode("ascii"), hashlib.sha256
    ).digest()

    return encoded + "." + _b64encode(signature)


def _verify_token(token):
    try:
        if not isinstance(token, str) or len(token) > 2048:
            return None

        encoded, supplied_signature = token.split(".", 1)

        expected_signature = hmac.new(
            _TOKEN_SECRET, encoded.encode("ascii"), hashlib.sha256
        ).digest()

        actual_signature = _b64decode(supplied_signature)

        if not hmac.compare_digest(expected_signature, actual_signature):
            return None

        payload = json.loads(_b64decode(encoded))

        key = payload.get("key")
        expires = payload.get("exp")

        if not isinstance(key, str) or not _ALLOWED_KEY.fullmatch(key):
            return None

        if not isinstance(expires, int) or expires <= int(time.time()):
            return None

        return payload

    except Exception:
        return None


def _cleanup_expired():
    """Remove chart files older than the configured lifetime."""
    cutoff = time.time() - CHART_TTL_SECONDS

    try:
        for path in CHART_DIR.iterdir():
            if not path.is_file():
                continue

            try:
                if path.stat().st_mtime < cutoff:
                    path.unlink(missing_ok=True)
            except OSError:
                pass
    except OSError:
        pass


def register_chart(path):
    """
    Store one generated chart temporarily and return its signed URL.
    """
    path = Path(path)

    if not path.is_file():
        raise ChartStorageError("Generated chart file does not exist.")

    suffix = path.suffix.lower().lstrip(".")

    if suffix not in _ALLOWED_EXTENSIONS:
        raise ChartStorageError("Unsupported chart file format.")

    _cleanup_expired()

    key = f"{uuid.uuid4().hex}.{suffix}"
    destination = CHART_DIR / key

    try:
        if path.resolve() != destination.resolve():
            shutil.copyfile(path, destination)

        os.utime(destination, None)

    except OSError as exc:
        raise ChartStorageError(
            f"Chart could not be stored temporarily: {exc}"
        ) from exc

    finally:
        try:
            if path.resolve() != destination.resolve():
                path.unlink(missing_ok=True)
        except OSError:
            pass

    token = _sign_payload({
        "key": key,
        "exp": int(time.time()) + CHART_TTL_SECONDS,
    })

    return f"/temporary-charts/{token}"


def resolve_chart(token):
    """
    Verify a signed token and retrieve its temporary chart.
    Returns (chart_bytes, media_type), or None for invalid/expired links.
    """
    payload = _verify_token(token)

    if payload is None:
        return None

    _cleanup_expired()

    chart_path = CHART_DIR / payload["key"]

    try:
        if not chart_path.is_file():
            return None

        chart_bytes = chart_path.read_bytes()

        media_type = (
            mimetypes.guess_type(str(chart_path))[0]
            or "application/octet-stream"
        )

        return chart_bytes, media_type

    except OSError as exc:
        raise ChartStorageError(
            f"Temporary chart could not be retrieved: {exc}"
        ) from exc

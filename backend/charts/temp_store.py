"""
Private temporary chart storage for GmS Stat Cloud.

Charts are stored in a private Cloudflare R2 bucket.
Access is controlled by signed tokens valid for 15 minutes.
No datasets or analysis tables are uploaded.
"""

import base64
import hashlib
import hmac
import json
import mimetypes
import os
import re
import time
import uuid
from pathlib import Path
from tempfile import gettempdir


CHART_DIR = Path(gettempdir()) / "gms_stat_cloud_charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

CHART_TTL_SECONDS = 15 * 60

_ALLOWED_KEY = re.compile(
    r"^charts/[0-9a-f]{32}\.(png|jpg|jpeg|tif|tiff|svg|pdf)$"
)


class ChartStorageError(RuntimeError):
    pass


def _required_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise ChartStorageError(
            f"Required environment variable is missing: {name}"
        )
    return value


def _get_s3_client():
    import boto3

    return boto3.client(
        "s3",
        endpoint_url=_required_env("R2_ENDPOINT_URL"),
        aws_access_key_id=_required_env("R2_ACCESS_KEY_ID"),
        aws_secret_access_key=_required_env("R2_SECRET_ACCESS_KEY"),
        region_name="auto",
    )


def _bucket():
    return _required_env("R2_BUCKET_NAME")


def _secret():
    return _required_env("CHART_TOKEN_SECRET").encode("utf-8")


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
        _secret(), encoded.encode("ascii"), hashlib.sha256
    ).digest()

    return encoded + "." + _b64encode(signature)


def _verify_token(token):
    try:
        if not isinstance(token, str) or len(token) > 2048:
            return None

        encoded, supplied_signature = token.split(".", 1)

        expected_signature = hmac.new(
            _secret(), encoded.encode("ascii"), hashlib.sha256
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


def register_chart(path):
    """
    Upload one generated chart to private R2 and return its signed URL.
    """
    path = Path(path)

    if not path.is_file():
        raise ChartStorageError("Generated chart file does not exist.")

    suffix = path.suffix.lower().lstrip(".")

    if suffix not in {"png", "jpg", "jpeg", "tif", "tiff", "svg", "pdf"}:
        raise ChartStorageError("Unsupported chart file format.")

    key = f"charts/{uuid.uuid4().hex}.{suffix}"
    content_type = (
        mimetypes.guess_type(str(path))[0]
        or "application/octet-stream"
    )

    try:
        client = _get_s3_client()

        with path.open("rb") as chart_file:
            client.put_object(
                Bucket=_bucket(),
                Key=key,
                Body=chart_file,
                ContentType=content_type,
                CacheControl="private, no-store, max-age=0",
            )

    except Exception as exc:
        raise ChartStorageError(
            f"Chart could not be uploaded to private R2 storage: {exc}"
        ) from exc

    finally:
        # Local chart files are not retained after upload.
        try:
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
    Verify a signed token and retrieve the chart from private R2.
    Returns (chart_bytes, media_type), or None for invalid/expired links.
    """
    payload = _verify_token(token)

    if payload is None:
        return None

    try:
        response = _get_s3_client().get_object(
            Bucket=_bucket(),
            Key=payload["key"],
        )

        body = response["Body"]

        try:
            chart_bytes = body.read()
        finally:
            body.close()

        media_type = (
            response.get("ContentType")
            or mimetypes.guess_type(payload["key"])[0]
            or "application/octet-stream"
        )

        return chart_bytes, media_type

    except Exception as exc:
        raise ChartStorageError(
            f"Chart retrieval from private R2 storage failed: {exc}"
        ) from exc

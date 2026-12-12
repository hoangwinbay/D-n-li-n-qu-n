import hashlib
import hmac
import secrets
import time
import urllib.parse
import urllib.request
import json

from .config import settings


def generate_key(prefix: str, tier: str = "day") -> str:
    token = secrets.token_urlsafe(12).replace("-", "").replace("_", "")[:16]
    return f"{prefix}-{tier}-{token}"


def generate_session_id() -> str:
    return secrets.token_hex(16)


def generate_step_token() -> str:
    return secrets.token_urlsafe(18)


def compute_hmac(payload: str, secret: str | None = None) -> str:
    key = (secret or settings.hmac_secret).encode("utf-8")
    return hmac.new(key, payload.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_hmac(payload: str, signature: str, timestamp: int, max_skew_sec: int = 300) -> bool:
    if not signature:
        return False
    now = int(time.time())
    if abs(now - timestamp) > max_skew_sec:
        return False
    expected = compute_hmac(f"{payload}:{timestamp}")
    return hmac.compare_digest(expected, signature.lower())


def verify_turnstile(token: str | None) -> bool:
    # When no secret is configured (local dev/test), allow non-empty token
    if not settings.turnstile_secret:
        return bool(token)
    if not token:
        return False
    data = urllib.parse.urlencode(
        {"secret": settings.turnstile_secret, "response": token}
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://challenges.cloudflare.com/turnstile/v0/siteverify",
        data=data,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return bool(body.get("success"))
    except Exception:
        return False

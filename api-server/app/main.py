from datetime import datetime, timedelta, timezone
from typing import Optional
from urllib.parse import urlencode

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .config import settings
from .db import get_conn, init_db
from .security import (
    compute_hmac,
    generate_key,
    generate_session_id,
    generate_step_token,
    verify_hmac,
    verify_turnstile,
)

VN_TZ = timezone(timedelta(hours=7))


def now_vn() -> datetime:
    return datetime.now(VN_TZ)


def end_of_today_vn() -> datetime:
    n = now_vn()
    return n.replace(hour=23, minute=59, second=59, microsecond=0)


app = FastAPI(title=settings.app_name, version=settings.app_version)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


class AuthVerifyRequest(BaseModel):
    key: str = Field(..., min_length=6, max_length=64)
    device_id: str = Field(..., min_length=8, max_length=128)
    device_model: str = Field(default="Unknown", max_length=64)
    app_version: str = Field(default="1.0.0", max_length=32)
    package_name: str = Field(default="com.garena.game.kgvn", max_length=128)
    timestamp: int
    signature: str


class KeyInitRequest(BaseModel):
    turnstile_token: str = Field(..., min_length=1)


class AdminCreateKeysRequest(BaseModel):
    count: int = Field(default=1, ge=1, le=100)
    tier: str = Field(default="vip", pattern="^(free|day|vip|week|month)$")
    days: int = Field(default=7, ge=1, le=365)


class AdminBanRequest(BaseModel):
    device_id: str = Field(..., min_length=8, max_length=128)
    reason: str = Field(default="Policy violation", max_length=256)


def require_admin(x_admin_token: Optional[str]) -> None:
    if not x_admin_token or x_admin_token != settings.admin_token:
        raise HTTPException(status_code=401, detail="Invalid admin token")


@app.get("/api/v1/status")
def get_status(package: str = Query(default=settings.target_package)) -> dict:
    return {
        "ok": True,
        "server_version": settings.app_version,
        "min_client_version": settings.min_client_version,
        "target_package": package,
        "target_game_version": settings.target_game_version,
        "maintenance": settings.maintenance_mode,
        "maintenance_message": settings.maintenance_message,
        "server_time_vn": now_vn().isoformat(),
    }


@app.post("/api/v1/auth/verify")
def verify_auth(req: AuthVerifyRequest) -> dict:
    if settings.maintenance_mode:
        raise HTTPException(status_code=503, detail=settings.maintenance_message or "Maintenance")

    payload = f"{req.key}|{req.device_id}|{req.package_name}"
    if not verify_hmac(payload, req.signature, req.timestamp):
        raise HTTPException(status_code=403, detail="Invalid request signature")

    with get_conn() as conn:
        ban = conn.execute(
            "SELECT reason FROM device_bans WHERE device_id = ?", (req.device_id,)
        ).fetchone()
        if ban:
            raise HTTPException(status_code=403, detail=f"Device banned: {ban['reason']}")

        row = conn.execute(
            "SELECT * FROM licenses WHERE key_code = ?", (req.key,)
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Key not found")
        if row["revoked"]:
            raise HTTPException(status_code=403, detail="Key revoked")

        expires_at = datetime.fromisoformat(row["expires_at"])
        if now_vn() > expires_at:
            raise HTTPException(status_code=403, detail="Key expired")

        bound = row["bound_device_id"]
        if bound and bound != req.device_id:
            raise HTTPException(status_code=403, detail="Key already bound to another device")

        if not bound:
            conn.execute(
                "UPDATE licenses SET bound_device_id = ?, device_model = ? WHERE key_code = ?",
                (req.device_id, req.device_model, req.key),
            )

    # Dynamic runtime config returned only after valid auth
    session_token = compute_hmac(f"{req.key}|{req.device_id}|{row['expires_at']}")
    return {
        "ok": True,
        "tier": row["tier"],
        "expires_at": row["expires_at"],
        "device_id": req.device_id,
        "session_token": session_token,
        "runtime_config": {
            "target_package": settings.target_package,
            "target_game_version": settings.target_game_version,
            "il2cpp_lib": "libResources.so",
            "features": {
                "maphack": True,
                "cooldown_hud": True,
                "camera_slider": True,
                "aim_assist": True,
                "auto_talent": True,
                "skin_override": True,
            },
        },
    }


@app.post("/api/v1/key/init")
def init_key_session(req: KeyInitRequest) -> dict:
    if not verify_turnstile(req.turnstile_token):
        raise HTTPException(status_code=400, detail="Turnstile verification failed")

    session_id = generate_session_id()
    t1 = generate_step_token()
    t2 = generate_step_token()
    now = now_vn()
    exp = now + timedelta(minutes=20)

    with get_conn() as conn:
        conn.execute(
            """
            INSERT INTO key_sessions (session_id, step, step1_token, step2_token, created_at, expires_at)
            VALUES (?, 0, ?, ?, ?, ?)
            """,
            (session_id, t1, t2, now.isoformat(), exp.isoformat()),
        )

    step1_url = f"{settings.shortener_step1_base}?{urlencode({'session_id': session_id, 'token': t1, 'stage': 1})}"
    return {
        "ok": True,
        "session_id": session_id,
        "step": 1,
        "next_url": step1_url,
        "expires_at": exp.isoformat(),
    }


@app.get("/api/v1/key/step")
def advance_key_step(
    session_id: str = Query(...),
    token: str = Query(...),
) -> dict:
    with get_conn() as conn:
        sess = conn.execute(
            "SELECT * FROM key_sessions WHERE session_id = ?", (session_id,)
        ).fetchone()
        if not sess:
            raise HTTPException(status_code=404, detail="Session not found")
        if now_vn() > datetime.fromisoformat(sess["expires_at"]):
            raise HTTPException(status_code=403, detail="Session expired")

        if sess["issued_key"]:
            return {"ok": True, "completed": True, "key": sess["issued_key"]}

        if sess["step"] == 0:
            if token != sess["step1_token"]:
                raise HTTPException(status_code=403, detail="Invalid step 1 token")
            conn.execute(
                "UPDATE key_sessions SET step = 1 WHERE session_id = ?", (session_id,)
            )
            step2_url = f"{settings.shortener_step2_base}?{urlencode({'session_id': session_id, 'token': sess['step2_token'], 'stage': 2})}"
            return {
                "ok": True,
                "completed": False,
                "step": 2,
                "next_url": step2_url,
            }

        if sess["step"] == 1:
            if token != sess["step2_token"]:
                raise HTTPException(status_code=403, detail="Invalid step 2 token")
            new_key = generate_key(settings.key_prefix, tier="day")
            now = now_vn()
            exp = end_of_today_vn()
            conn.execute(
                """
                INSERT INTO licenses (key_code, tier, created_at, expires_at, revoked)
                VALUES (?, 'free', ?, ?, 0)
                """,
                (new_key, now.isoformat(), exp.isoformat()),
            )
            conn.execute(
                "UPDATE key_sessions SET step = 2, issued_key = ? WHERE session_id = ?",
                (new_key, session_id),
            )
            return {
                "ok": True,
                "completed": True,
                "key": new_key,
                "expires_at": exp.isoformat(),
            }

    raise HTTPException(status_code=400, detail="Invalid session state")


@app.get("/api/v1/key/mock-shortener")
def mock_shortener(
    session_id: str = Query(...),
    token: str = Query(...),
    stage: int = Query(...),
) -> dict:
    # Local dev helper simulating shortener redirect callback
    return {
        "ok": True,
        "message": f"Mock shortener stage {stage} completed. Call /api/v1/key/step with session_id & token.",
        "callback": f"/api/v1/key/step?session_id={session_id}&token={token}",
    }


@app.post("/api/v1/admin/keys")
def admin_create_keys(
    req: AdminCreateKeysRequest,
    x_admin_token: Optional[str] = Header(default=None),
) -> dict:
    require_admin(x_admin_token)
    now = now_vn()
    exp = end_of_today_vn() if req.tier == "free" else now + timedelta(days=req.days)
    keys = [generate_key(settings.key_prefix, tier=req.tier) for _ in range(req.count)]
    with get_conn() as conn:
        for k in keys:
            conn.execute(
                "INSERT INTO licenses (key_code, tier, created_at, expires_at, revoked) VALUES (?, ?, ?, ?, 0)",
                (k, req.tier, now.isoformat(), exp.isoformat()),
            )
    return {"ok": True, "keys": keys, "expires_at": exp.isoformat()}


@app.post("/api/v1/admin/ban")
def admin_ban_device(
    req: AdminBanRequest,
    x_admin_token: Optional[str] = Header(default=None),
) -> dict:
    require_admin(x_admin_token)
    with get_conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO device_bans (device_id, reason, banned_at) VALUES (?, ?, ?)",
            (req.device_id, req.reason, now_vn().isoformat()),
        )
    return {"ok": True, "banned": req.device_id}


@app.post("/api/v1/admin/reset-daily")
def admin_reset_daily(
    x_admin_token: Optional[str] = Header(default=None),
) -> dict:
    """Revokes all free keys (scheduled via cron at 00:00 VN time)."""
    require_admin(x_admin_token)
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE licenses SET revoked = 1 WHERE tier = 'free' AND revoked = 0"
        )
        count = cur.rowcount
    return {"ok": True, "revoked_free_keys": count}

import base64
import hashlib
import hmac
import json
import os
import time
from fastapi import APIRouter, Header, HTTPException

from app.schemas.auth import LoginRequest, LoginResponse, UserProfile

router = APIRouter(prefix="/api/auth", tags=["auth"])

_TOKEN_SECRET = os.getenv("RETAILAI_AUTH_SECRET", "retailai-dev-secret-2026").encode("utf-8")
_TOKEN_TTL_SECONDS = 60 * 60 * 12

DEMO_USERS = {
    "alex@retailai.io": {
        "id": "usr-1",
        "name": "Alex Stone",
        "email": "alex@retailai.io",
        "role": "Category Lead",
        "initials": "AS",
        "password_hash": hashlib.sha256(b"retailai2026").hexdigest(),
    },
    "maya@retailai.io": {
        "id": "usr-2",
        "name": "Maya Patel",
        "email": "maya@retailai.io",
        "role": "Pricing Analyst",
        "initials": "MP",
        "password_hash": hashlib.sha256(b"planner2026").hexdigest(),
    },
}


def _b64_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64_decode(encoded: str) -> bytes:
    padding = "=" * (-len(encoded) % 4)
    return base64.urlsafe_b64decode(encoded + padding)


def _create_token(email: str) -> str:
    payload = json.dumps({"sub": email, "exp": int(time.time()) + _TOKEN_TTL_SECONDS}).encode("utf-8")
    payload_b64 = _b64_encode(payload)
    sig = hmac.new(_TOKEN_SECRET, payload_b64.encode("ascii"), hashlib.sha256).digest()
    return f"{payload_b64}.{_b64_encode(sig)}"


def _verify_token(token: str) -> dict | None:
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        expected_sig = hmac.new(_TOKEN_SECRET, payload_b64.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(_b64_decode(sig_b64), expected_sig):
            return None
        payload = json.loads(_b64_decode(payload_b64).decode("utf-8"))
        if payload.get("exp", 0) < int(time.time()):
            return None
        return DEMO_USERS.get(payload.get("sub", ""))
    except Exception:
        return None


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest):
    """Authenticate a RetailAI user and issue a signed bearer token."""
    email = payload.email.strip().lower()
    user = DEMO_USERS.get(email)
    password_hash = hashlib.sha256(payload.password.encode("utf-8")).hexdigest()

    if user is None or not hmac.compare_digest(user["password_hash"], password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    return LoginResponse(
        access_token=_create_token(email),
        user=UserProfile(
            id=user["id"],
            name=user["name"],
            email=user["email"],
            role=user["role"],
            initials=user["initials"],
        ),
    )


@router.get("/me", response_model=UserProfile)
def get_current_user(authorization: str | None = Header(default=None)):
    """Validate the Bearer token and return the signed-in user's profile."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Not authenticated.")

    token = authorization.removeprefix("Bearer ").strip()
    user = _verify_token(token)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session.")

    return UserProfile(
        id=user["id"],
        name=user["name"],
        email=user["email"],
        role=user["role"],
        initials=user["initials"],
    )


@router.post("/logout")
def logout():
    """Acknowledge client sign-out."""
    return {"status": "logged_out"}

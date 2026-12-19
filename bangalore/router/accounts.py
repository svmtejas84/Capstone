"""Fudge Routing accounts: Google sign-in and per-user trip history.

The web app (Google Identity Services) and the Android app (Credential Manager) both
get a Google ID token for the *web* OAuth client ID, GOOGLE_OAUTH_CLIENT_ID. This module
checks that token against Google's public keys (signature, audience, issuer, expiry),
then issues its own signed session token. Users and their trips are stored as JSON
under data/live/accounts/, one file per Google account.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import threading
import time
from pathlib import Path
from typing import Any

import jwt

from shared.config import get_settings

ROOT = Path(__file__).resolve().parents[1]
ACCOUNTS_DIR = ROOT / "data" / "live" / "accounts"
SECRET_PATH = ROOT / "data" / "live" / "session_secret"
GOOGLE_CERTS = "https://www.googleapis.com/oauth2/v3/certs"
ISSUERS = ("accounts.google.com", "https://accounts.google.com")
SESSION_DAYS = 30
MAX_TRIPS = 200

_lock = threading.Lock()
_jwks: jwt.PyJWKClient | None = None


class AuthError(RuntimeError):
	def __init__(self, message: str, status: int = 401):
		super().__init__(message)
		self.status = status


def client_id() -> str:
	return get_settings().google_oauth_client_id


def _signing_key(token: str) -> Any:
	"""Google's public key for this token (cached by PyJWKClient). Tests replace this."""
	global _jwks
	if _jwks is None:
		_jwks = jwt.PyJWKClient(GOOGLE_CERTS, cache_keys=True, lifespan=3600)
	return _jwks.get_signing_key_from_jwt(token).key


def verify_google_token(id_token: str) -> dict[str, Any]:
	cid = client_id()
	if not cid:
		raise AuthError("Google sign-in is not set up on the server: add GOOGLE_OAUTH_CLIENT_ID to bangalore/.env", 503)
	try:
		claims = jwt.decode(id_token, _signing_key(id_token), algorithms=["RS256"], audience=cid,
							options={"require": ["exp", "iat", "iss", "sub", "aud"]}, leeway=60)
	except jwt.PyJWTError as exc:
		raise AuthError(f"Google sign-in token rejected: {exc}") from exc
	except Exception as exc:
		raise AuthError(f"Could not check the Google sign-in: {exc}", 502) from exc
	if claims.get("iss") not in ISSUERS:
		raise AuthError("Google sign-in token has the wrong issuer")
	return claims


# ── Session tokens (HMAC-signed, no server-side session table) ──

def _secret() -> bytes:
	with _lock:
		if SECRET_PATH.exists():
			return SECRET_PATH.read_bytes()
		SECRET_PATH.parent.mkdir(parents=True, exist_ok=True)
		key = secrets.token_bytes(32)
		SECRET_PATH.write_bytes(key)
		return key


def _b64(b: bytes) -> str:
	return base64.urlsafe_b64encode(b).decode().rstrip("=")


def _unb64(s: str) -> bytes:
	return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def issue_session(sub: str) -> str:
	body = _b64(json.dumps({"sub": sub, "exp": int(time.time()) + SESSION_DAYS * 86400}).encode())
	sig = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
	return f"{body}.{sig}"


def session_user(token: str | None) -> dict[str, Any]:
	if not token:
		raise AuthError("Sign in with Google first")
	try:
		body, sig = token.split(".", 1)
		good = _b64(hmac.new(_secret(), body.encode(), hashlib.sha256).digest())
		if not hmac.compare_digest(sig, good):
			raise ValueError("bad signature")
		data = json.loads(_unb64(body))
	except (ValueError, json.JSONDecodeError) as exc:
		raise AuthError("Session is not valid; sign in again") from exc
	if data.get("exp", 0) < time.time():
		raise AuthError("Session expired; sign in again")
	user = _load(data["sub"])
	if not user:
		raise AuthError("Account not found; sign in again")
	return user


# ── Storage ──

def _path(sub: str) -> Path:
	safe = "".join(c for c in sub if c.isalnum())[:64]
	return ACCOUNTS_DIR / f"{safe}.json"


def _load(sub: str) -> dict[str, Any] | None:
	try:
		return json.loads(_path(sub).read_text())
	except (OSError, ValueError):
		return None


def _save(user: dict[str, Any]) -> None:
	ACCOUNTS_DIR.mkdir(parents=True, exist_ok=True)
	tmp = _path(user["sub"]).with_suffix(".tmp")
	tmp.write_text(json.dumps(user, indent=1))
	tmp.replace(_path(user["sub"]))


def public(user: dict[str, Any]) -> dict[str, Any]:
	return {k: user.get(k) for k in ("sub", "email", "name", "picture", "created_at")} | {"trips": len(user.get("trips", []))}


def sign_in(id_token: str) -> dict[str, Any]:
	claims = verify_google_token(id_token)
	with _lock:
		user = _load(claims["sub"]) or {"sub": claims["sub"], "created_at": int(time.time()), "trips": []}
		user.update(email=claims.get("email"), name=claims.get("name") or claims.get("email"), picture=claims.get("picture"),
					last_login=int(time.time()))
		_save(user)
	return {"token": issue_session(user["sub"]), "user": public(user)}


def add_trip(user: dict[str, Any], trip: dict[str, Any]) -> dict[str, Any]:
	with _lock:
		fresh = _load(user["sub"]) or user
		trips = [t for t in fresh.get("trips", []) if t.get("start") != trip.get("start")]
		trips.insert(0, trip)
		fresh["trips"] = trips[:MAX_TRIPS]
		_save(fresh)
	return {"saved": True, "trips": len(fresh["trips"])}


def trips(user: dict[str, Any]) -> list[dict[str, Any]]:
	return user.get("trips", [])


def delete_account(user: dict[str, Any]) -> None:
	with _lock:
		_path(user["sub"]).unlink(missing_ok=True)

import os
import time

os.environ["TOXICITY_LIVE_DATA"] = "0"

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from router import accounts
from router.api.main import app
from shared.config import get_settings

CLIENT = "123-web.apps.googleusercontent.com"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _token(**over) -> str:
	claims = {"iss": "https://accounts.google.com", "aud": CLIENT, "sub": "1098765", "email": "rider@example.com",
			  "name": "Test Rider", "iat": int(time.time()), "exp": int(time.time()) + 600} | over
	return jwt.encode(claims, KEY, algorithm="RS256")


@pytest.fixture
def google(monkeypatch):
	monkeypatch.setattr(get_settings(), "google_oauth_client_id", CLIENT)
	monkeypatch.setattr(accounts, "_signing_key", lambda token: KEY.public_key())


def test_sign_in_session_and_trips(google) -> None:
	with TestClient(app) as client:
		assert client.get("/api/auth/config").json() == {"google_client_id": CLIENT, "enabled": True}
		res = client.post("/api/auth/google", json={"id_token": _token()})
		assert res.status_code == 200
		token = res.json()["token"]
		assert res.json()["user"]["email"] == "rider@example.com"
		h = {"Authorization": f"Bearer {token}"}
		assert client.get("/api/auth/me", headers=h).json()["name"] == "Test Rider"
		trip = {"name": "Walk to MG Road", "mode": "jogger", "start": 1.0, "end": 2.0, "distance_m": 900, "dose_ug": 12.5}
		assert client.post("/api/trips", json=trip, headers=h).json()["trips"] == 1
		assert client.post("/api/trips", json=trip, headers=h).json()["trips"] == 1  # same start: replaced, not duplicated
		assert client.get("/api/trips", headers=h).json()["trips"][0]["dose_ug"] == 12.5
		assert client.get("/api/trips").status_code == 401
		assert client.get("/api/trips", headers={"Authorization": "Bearer " + token[:-3] + "abc"}).status_code == 401
		assert client.delete("/api/auth/me", headers=h).json()["deleted"] is True
		assert client.get("/api/auth/me", headers=h).status_code == 401


def test_rejects_bad_google_tokens(google) -> None:
	with TestClient(app) as client:
		assert client.post("/api/auth/google", json={"id_token": _token(aud="someone-else")}).status_code == 401
		assert client.post("/api/auth/google", json={"id_token": _token(exp=int(time.time()) - 3600)}).status_code == 401
		assert client.post("/api/auth/google", json={"id_token": _token(iss="evil.example")}).status_code == 401
		other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
		forged = jwt.encode({"iss": "accounts.google.com", "aud": CLIENT, "sub": "1", "iat": int(time.time()), "exp": int(time.time()) + 60}, other, algorithm="RS256")
		assert client.post("/api/auth/google", json={"id_token": forged}).status_code == 401


def test_sign_in_disabled_without_client_id(monkeypatch) -> None:
	monkeypatch.setattr(get_settings(), "google_oauth_client_id", "")
	with TestClient(app) as client:
		assert client.get("/api/auth/config").json()["enabled"] is False
		res = client.post("/api/auth/google", json={"id_token": "x"})
		assert res.status_code == 503 and "GOOGLE_OAUTH_CLIENT_ID" in res.json()["detail"]

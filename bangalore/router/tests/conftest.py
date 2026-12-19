import pytest

from router import accounts, live_data, stake_audit, strava


@pytest.fixture(autouse=True)
def _isolate_runtime_files(tmp_path, monkeypatch):
	"""Keep tests from writing the real audit log or live-data cache."""
	monkeypatch.setattr(stake_audit, "AUDIT_FILE", tmp_path / "audit_log.jsonl")
	monkeypatch.setattr(live_data, "CACHE_PATH", tmp_path / "latest_snapshot.json")
	monkeypatch.setattr(strava, "TOKEN_PATH", tmp_path / "strava_tokens.json")
	monkeypatch.setattr(accounts, "ACCOUNTS_DIR", tmp_path / "accounts")
	monkeypatch.setattr(accounts, "SECRET_PATH", tmp_path / "session_secret")

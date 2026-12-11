import pytest

from router import live_data, stake_audit


@pytest.fixture(autouse=True)
def _isolate_runtime_files(tmp_path, monkeypatch):
	"""Keep tests from writing the real audit log or live-data cache."""
	monkeypatch.setattr(stake_audit, "AUDIT_FILE", tmp_path / "audit_log.jsonl")
	monkeypatch.setattr(live_data, "CACHE_PATH", tmp_path / "latest_snapshot.json")

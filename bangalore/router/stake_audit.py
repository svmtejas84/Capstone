"""Tamper-evident record of every planned route (the "stake hash").

Each route response carries the SHA-256 of a canonical JSON record: the chosen
route, a fingerprint of the air data it was planned on, the time, and request
metadata. Records are kept in Redis when it is reachable and always appended to
data/live/audit_log.jsonl, so they survive a restart. Verification re-hashes the
stored record: a record whose content no longer matches its hash is reported as
tampered, not merely "found".
"""
from __future__ import annotations

import hashlib
import json
import logging
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from shared.redis_client import RedisStore

ROOT = Path(__file__).resolve().parents[1]
AUDIT_LOG_KEY = "toxicity:audit_log"
AUDIT_FILE = ROOT / "data/live/audit_log.jsonl"

_AUDIT_STORE: dict[str, dict[str, object]] = {}
_lock = threading.Lock()
_file_loaded = False


def _canonical(payload: dict[str, Any]) -> str:
	return json.dumps(payload, sort_keys=True, default=str)


def _digest(payload: dict[str, Any]) -> str:
	return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


def _load_file() -> None:
	global _file_loaded
	if _file_loaded:
		return
	_file_loaded = True
	try:
		for line in AUDIT_FILE.read_text().splitlines():
			try:
				row = json.loads(line)
				_AUDIT_STORE.setdefault(row["hash"], row["record"])
			except (ValueError, KeyError):
				continue
	except OSError:
		pass


def create_audit(
	route: list[tuple[float, float]] | list[list[float]],
	env_seed: str,
	store: RedisStore | None = None,
	meta: dict[str, object] | None = None,
) -> tuple[str, dict[str, object]]:
	ts = datetime.now(UTC).isoformat()
	payload: dict[str, Any] = {"route": [list(p) for p in route], "env_seed": env_seed, "timestamp": ts}
	if meta:
		payload["meta"] = meta
	# Round-trip through JSON so the stored record hashes exactly as it will be re-read.
	payload = json.loads(_canonical(payload))
	stake_hash = _digest(payload)
	with _lock:
		_load_file()
		_AUDIT_STORE[stake_hash] = payload
		try:
			AUDIT_FILE.parent.mkdir(parents=True, exist_ok=True)
			with AUDIT_FILE.open("a") as fh:
				fh.write(json.dumps({"hash": stake_hash, "record": payload}, sort_keys=True) + "\n")
		except OSError:
			pass
	if store is not None:
		try:
			store.hset(AUDIT_LOG_KEY, stake_hash, _canonical(payload))
		except Exception as exc:  # noqa: BLE001 - Redis is optional; the file log is authoritative
			logging.getLogger(__name__).debug("redis audit write skipped: %s", exc)
	return stake_hash, payload


def verify_audit(stake_hash: str, store: RedisStore | None = None) -> dict[str, object]:
	record: dict[str, Any] | None = None
	location = None
	if store is not None:
		try:
			raw = store.hget(AUDIT_LOG_KEY, stake_hash)
			if raw:
				record, location = json.loads(raw), "redis"
		except Exception:  # noqa: BLE001 - fall back on any failure
			record = None
	if record is None:
		with _lock:
			_load_file()
			rec = _AUDIT_STORE.get(stake_hash)
		if rec is not None:
			record, location = dict(rec), "audit_log.jsonl"
	if record is None:
		return {"valid": False, "found": False, "reason": "No record with this hash."}
	recomputed = _digest(record)
	ok = recomputed == stake_hash
	return {"valid": ok, "found": True, "recomputed_hash": recomputed, "stored_in": location,
			"reason": None if ok else "Record content does not match its hash (tampered).", **record}


def recent_audits(limit: int = 20) -> list[dict[str, object]]:
	with _lock:
		_load_file()
		items = list(_AUDIT_STORE.items())[-limit:]
	out = []
	for h, rec in reversed(items):
		meta = rec.get("meta") or {}
		out.append({"stake_hash": h, "timestamp": rec.get("timestamp"), "mode": meta.get("mode"),
					"label": meta.get("label"), "dose_ug": meta.get("dose_ug"), "points": len(rec.get("route") or [])})
	return out

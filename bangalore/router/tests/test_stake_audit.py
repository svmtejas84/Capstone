import json

from router import stake_audit
from router.stake_audit import create_audit, verify_audit


def test_create_and_verify_audit() -> None:
	stake_hash, _ = create_audit([(13.0, 77.5), (13.1, 77.6)], "seed-1")
	result = verify_audit(stake_hash)
	assert result["valid"] is True
	assert result["recomputed_hash"] == stake_hash


def test_verify_audit_missing() -> None:
	assert verify_audit("no-such-hash")["valid"] is False


def test_tampered_record_fails_verification() -> None:
	stake_hash, _ = create_audit([(13.0, 77.5), (13.1, 77.6)], "seed-2")
	stake_audit._AUDIT_STORE[stake_hash] = json.loads(json.dumps({**stake_audit._AUDIT_STORE[stake_hash], "env_seed": "edited"}))
	result = verify_audit(stake_hash)
	assert result["found"] is True and result["valid"] is False

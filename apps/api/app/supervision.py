"""Approval binds the exact advisory execution snapshot; no external authorization."""
import hashlib
import json
from datetime import datetime, timezone


def fingerprint(workflow_id, task, steps, contexts):
    payload = dict(workflow_id=workflow_id, task=task, steps=steps, contexts=contexts)
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode()).hexdigest()


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

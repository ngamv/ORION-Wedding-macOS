"""Identity of an explicit retry; never automatically repeat uncertain actions."""
import re
from app.supervision import fingerprint


def execution_identity(key, workflow_id, task, steps):
    if not isinstance(key, str) or not re.fullmatch(r'[A-Za-z0-9._-]{16,128}', key):
        raise ValueError('Clé d’idempotence invalide')
    return fingerprint(workflow_id, task, steps, [])

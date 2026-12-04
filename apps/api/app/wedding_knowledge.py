"""Read-only draft catalog; never injected as validated knowledge."""
import json
from pathlib import Path

def catalog(domain=None, agent_id=None):
    rows=json.loads(Path(__file__).with_name('wedding_knowledge.json').read_text(encoding='utf-8'))
    return [r for r in rows if (domain is None or r['domain']==domain) and (agent_id is None or r['agent_id']==agent_id)]

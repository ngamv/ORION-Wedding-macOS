"""Draft reference catalogue; deterministic planning, no external actions."""
import json
from pathlib import Path
from datetime import date, timedelta

def catalogue():
    return json.loads(Path(__file__).with_name('wedding_tasks.json').read_text(encoding='utf-8'))

def plan(wedding_date, options):
    if type(wedding_date) is not date or not isinstance(options, dict) or any(type(v) is not bool for v in options.values()):
        raise ValueError('Date ou options invalides')
    rows=[r for r in catalogue() if not r['condition'] or options.get(r['condition'],False)]
    ids={r['id'] for r in rows}
    return [{**r,'due_date':(wedding_date+timedelta(days=r['offset_days'])).isoformat(),'dependencies':[d for d in r['dependencies'] if d in ids]} for r in rows]

def pending(rows, completed, today):
    return [{**r,'blocked':not set(r['dependencies']).issubset(completed),'overdue':date.fromisoformat(r['due_date'])<today} for r in rows if r['id'] not in completed]

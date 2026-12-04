"""Bounded, explicit context snapshots. Dates describe the source, not validation."""
from datetime import datetime, timezone, timedelta
import json

DYNAMIC_TYPES = frozenset({'Client','Project','Event','Budget','Payment','Quote','Contract','Task','Metric','Marriage','Supplier','RSVP'})
MAX_AGE_DAYS = 30


def build_dynamic_context(rows, requested, now=None, budget=8000):
    now = now or datetime.now(timezone.utc)
    if len(requested)>6 or len(set(requested))!=len(requested):
        raise ValueError('Sélection dynamique invalide')
    by_id = {r['id']:r for r in rows}
    result=[]
    for eid in requested:
        row=by_id.get(eid)
        if not row or row.get('validated') is not True or row.get('kind') not in DYNAMIC_TYPES:
            raise ValueError('Contexte dynamique indisponible ou non validé')
        try:
            observed=datetime.fromisoformat(row['observed_at'])
            if observed.tzinfo is None or observed>now or now-observed>timedelta(days=MAX_AGE_DAYS):
                raise ValueError()
        except (KeyError,TypeError,ValueError):
            raise ValueError('Date source absente, future ou obsolète') from None
        item={k:row[k] for k in ('id','version','kind','title','content','source','observed_at')}
        budget-=len(json.dumps(item,ensure_ascii=False))
        if budget<0: raise ValueError('Contexte dynamique trop volumineux')
        result.append(item)
    return result

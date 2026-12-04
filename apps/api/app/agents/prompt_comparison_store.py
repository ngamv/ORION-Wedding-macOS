"""Append-only local comparison evidence. No activation; caller owns transaction."""
import json
from sqlalchemy import text
from app.agents.prompt_comparison import compare
from app.agents.prompt_optimizer import digest

DDL = '''CREATE TABLE IF NOT EXISTS prompt_comparisons (
 owner INTEGER NOT NULL, dossier TEXT NOT NULL, evidence_id TEXT NOT NULL,
 payload TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(owner,dossier,evidence_id))'''

async def record(db, owner, dossier, proposal, original, cases):
    if type(owner) is not int or owner < 1 or not isinstance(dossier,str) or not dossier.strip():
        raise ValueError('Périmètre invalide')
    if not isinstance(cases,list) or len(cases)>1000:
        raise ValueError('Nombre de cas invalide')
    result = compare(proposal, original, cases)
    rows = sorted(({k:c[k] for k in ('case_id','baseline_rating','candidate_rating')} for c in cases),key=lambda c:c['case_id'])
    payload = json.dumps({'agent_id':proposal['agent_id'],'baseline_sha256':proposal['baseline_sha256'],
        'candidate_sha256':proposal['candidate_sha256'],'cases':rows,'result':result},sort_keys=True,ensure_ascii=False)
    key = digest(payload)
    await db.execute(text(DDL))
    await db.execute(text('INSERT INTO prompt_comparisons(owner,dossier,evidence_id,payload) VALUES (:o,:d,:k,:p) ON CONFLICT(owner,dossier,evidence_id) DO NOTHING'),dict(o=owner,d=dossier,k=key,p=payload))
    return key

async def read(db, owner, dossier, key):
    await db.execute(text(DDL))
    row = (await db.execute(text('SELECT payload FROM prompt_comparisons WHERE owner=:o AND dossier=:d AND evidence_id=:k'),dict(o=owner,d=dossier,k=key))).scalar()
    return json.loads(row) if row is not None else None

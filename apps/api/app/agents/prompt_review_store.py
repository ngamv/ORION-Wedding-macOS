"""Immutable human review of comparison evidence; never authorizes activation."""
from sqlalchemy import text
from app.agents.prompt_comparison_store import read

DDL = '''CREATE TABLE IF NOT EXISTS prompt_reviews (
 owner INTEGER NOT NULL, dossier TEXT NOT NULL, evidence_id TEXT NOT NULL,
 decision TEXT NOT NULL, reason TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(owner,dossier,evidence_id))'''

async def review(db, owner, dossier, key, decision, reason):
    if type(owner) is not int or owner < 1 or not isinstance(dossier,str) or not dossier.strip():
        raise ValueError('Périmètre invalide')
    if decision not in ('accept_for_testing','reject') or not isinstance(reason,str) or not reason.strip() or len(reason)>2000:
        raise ValueError('Décision invalide')
    evidence = await read(db,owner,dossier,key)
    if evidence is None:
        raise ValueError('Comparaison introuvable')
    if decision == 'accept_for_testing' and not evidence['result']['eligible_for_human_review']:
        raise ValueError('Comparaison non admissible')
    await db.execute(text(DDL))
    params=dict(o=owner,d=dossier,k=key,v=decision,r=reason.strip())
    await db.execute(text('INSERT INTO prompt_reviews(owner,dossier,evidence_id,decision,reason) VALUES (:o,:d,:k,:v,:r) ON CONFLICT(owner,dossier,evidence_id) DO NOTHING'),params)
    row=await get_review(db,owner,dossier,key)
    if (row['decision'],row['reason']) != (decision,reason.strip()):
        raise ValueError('Décision déjà enregistrée')
    return row

async def get_review(db,owner,dossier,key):
    await db.execute(text(DDL))
    row=(await db.execute(text('SELECT decision,reason,created_at FROM prompt_reviews WHERE owner=:o AND dossier=:d AND evidence_id=:k'),dict(o=owner,d=dossier,k=key))).mappings().first()
    return dict(row,activation_authorized=False) if row is not None else None

"""Local SQLite outbox, no external delivery. Atomic reconciliation per dossier."""
import json
from sqlalchemy import text
from app.wedding_automation import candidates

DDL = '''CREATE TABLE IF NOT EXISTS wedding_reminder_registry (
 owner INTEGER NOT NULL, dossier TEXT NOT NULL, reminder_key TEXT NOT NULL,
 revision INTEGER NOT NULL, payload TEXT NOT NULL, state TEXT NOT NULL,
 PRIMARY KEY(owner,dossier,reminder_key))'''

async def reconcile(db, owner, dossier, revision, data, today):
    rows = candidates(dossier, revision, data, today)
    await db.execute(text(DDL))
    latest = (await db.execute(text('SELECT MAX(revision) FROM wedding_reminder_registry WHERE owner=:owner AND dossier=:dossier'), {'owner':owner,'dossier':dossier})).scalar()
    if latest is not None and revision < latest:
        raise ValueError('Révision obsolète du registre')
    await db.execute(text("UPDATE wedding_reminder_registry SET state='obsolete', revision=:revision WHERE owner=:owner AND dossier=:dossier AND state='pending'"), {'owner':owner,'dossier':dossier,'revision':revision})
    for row in rows:
        await db.execute(text('''INSERT INTO wedding_reminder_registry VALUES (:owner,:dossier,:key,:revision,:payload,'pending')
 ON CONFLICT(owner,dossier,reminder_key) DO UPDATE SET revision=excluded.revision,payload=excluded.payload,state='pending' '''), dict(owner=owner,dossier=dossier,key=row['key'],revision=revision,payload=json.dumps(row,ensure_ascii=False)))
    return len(rows)

"""SQLite mission ledger. Uncertain executions are never automatically replayed."""
import hashlib
import json

DDL = '''CREATE TABLE IF NOT EXISTS wedding_missions (
 owner INTEGER NOT NULL, dossier TEXT NOT NULL, mission_key TEXT NOT NULL,
 revision INTEGER NOT NULL, task_id INTEGER NOT NULL, context TEXT NOT NULL,
 state TEXT NOT NULL, result TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 reviewed_at TEXT, PRIMARY KEY(owner,dossier,mission_key))'''
RESERVE = '''INSERT INTO wedding_missions(owner,dossier,mission_key,revision,task_id,context,state)
 SELECT :owner,:dossier,:key,:revision,:task_id,:context,'running'
 WHERE EXISTS (SELECT 1 FROM wedding_dossiers WHERE id=:dossier AND user_id=:owner AND revision=:revision)
 ON CONFLICT(owner,dossier,mission_key) DO NOTHING'''
FINISH = '''UPDATE wedding_missions SET state=:state,result=:result
 WHERE owner=:owner AND dossier=:dossier AND mission_key=:key AND state='running' '''
REVIEW = '''UPDATE wedding_missions SET state=:state,reviewed_at=CURRENT_TIMESTAMP
 WHERE owner=:owner AND dossier=:dossier AND mission_key=:key AND state='awaiting_human_review'
 AND EXISTS (SELECT 1 FROM wedding_dossiers WHERE id=:dossier AND user_id=:owner AND revision=wedding_missions.revision)'''
READ = '''SELECT mission_key,revision,task_id,state,result,created_at,reviewed_at FROM wedding_missions
 WHERE owner=:owner AND dossier=:dossier ORDER BY created_at DESC,mission_key LIMIT 100'''

def identity(revision, mission):
    context=json.dumps(mission,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
    key=hashlib.sha256(f'{revision}:{context}'.encode()).hexdigest()
    return key,context

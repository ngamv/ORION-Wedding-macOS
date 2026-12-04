"""Durable checkpoints using the existing mission ledger; never replay."""
import json
from sqlalchemy import text
from app.wedding_mission_store import DDL, RESERVE, FINISH, identity
from app.wedding_coordination import coordinate

class CheckpointConflict(RuntimeError):
    pass

async def run_sequence(db, owner, dossier, revision, missions, registry, *, approved):
    params = {}
    for mission in missions:
        key, context = identity(revision, mission)
        params[mission['task_id']] = dict(owner=owner,dossier=dossier,revision=revision,key=key,context=context,task_id=mission['task_id'])
    async def checkpoint(task_id, state, result):
        p = params[task_id]
        try:
            if state == 'running':
                await db.execute(text(DDL))
                changed = await db.execute(text(RESERVE),p)
            else:
                changed = await db.execute(text(FINISH),dict(p,state=state,result=json.dumps(result,ensure_ascii=False,allow_nan=False) if result is not None else None))
            if changed.rowcount != 1:
                raise CheckpointConflict('Mission existante ou révision obsolète')
            await db.commit()
        except Exception:
            await db.rollback()
            raise
    return await coordinate(missions,registry,approved=approved,checkpoint=checkpoint)

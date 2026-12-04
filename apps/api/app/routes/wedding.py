"""Wedding advisory API and persistent dossiers; no external actions."""
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, StrictBool, StrictInt, StrictStr
from app.auth import get_current_user, require_not_readonly
from app.wedding_tasks import catalogue
from app.wedding_execution import queue, dispatch

router = APIRouter(prefix='/wedding', tags=['wedding'])

class PlanRequest(BaseModel):
    wedding_date: date
    today: date
    options: dict[str, StrictBool] = Field(default_factory=dict)
    completed: list[StrictInt] = Field(default_factory=list, max_length=100)

class QueueRequest(PlanRequest):
    horizon: StrictInt = Field(default=7, ge=0, le=365)

class MissionRequest(PlanRequest):
    task_id: StrictInt = Field(ge=1, le=100)
    inputs: dict[str, StrictStr]
    version: StrictStr = Field(max_length=32)
    approved: StrictBool = False

@router.get('/catalogue')
async def get_catalogue(user=Depends(get_current_user)):
    return catalogue()

@router.post('/queue')
async def get_queue(body: QueueRequest, user=Depends(get_current_user)):
    try:
        return queue(body.wedding_date, body.options, body.completed, body.today, body.horizon)
    except (ValueError, OverflowError) as exc:
        raise HTTPException(422, 'Date, options ou historique invalides') from exc

@router.post('/prepare')
async def prepare_mission(body: MissionRequest, user=Depends(require_not_readonly)):
    try:
        return dispatch(body.wedding_date, body.options, body.completed, body.today, body.task_id, body.inputs, body.version, body.approved)
    except (ValueError, OverflowError) as exc:
        raise HTTPException(422, 'Mission indisponible ou entrées invalides') from exc

from uuid import uuid4
from sqlalchemy import select, update
from app.database import get_db
from app.models import WeddingDossier, WeddingDossierAudit
from app.wedding_dossiers import snapshot

class DossierRequest(BaseModel):
    wedding_date: date
    options: dict[str, StrictBool] = Field(default_factory=dict)
    completed: list[StrictInt] = Field(default_factory=list, max_length=100)

class DossierUpdate(DossierRequest):
    revision: StrictInt = Field(ge=1)

def dossier_data(body):
    try:
        return snapshot(body.wedding_date, body.options, body.completed)
    except (ValueError, OverflowError) as exc:
        raise HTTPException(422, 'Dossier incohérent') from exc

@router.post('/dossiers', status_code=201)
async def create_dossier(body: DossierRequest, user=Depends(require_not_readonly), db=Depends(get_db)):
    data = dossier_data(body)
    row = WeddingDossier(id=str(uuid4()), user_id=user.id, revision=1, data=data)
    db.add(row)
    db.add(WeddingDossierAudit(dossier_id=row.id, user_id=user.id, revision=1, action="create"))
    await db.commit()
    return {'id': row.id, 'revision': 1, **data}

@router.get('/dossiers/{dossier_id}')
async def read_dossier(dossier_id: str, user=Depends(get_current_user), db=Depends(get_db)):
    row = (await db.execute(select(WeddingDossier).where(WeddingDossier.id == dossier_id, WeddingDossier.user_id == user.id))).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, 'Dossier introuvable')
    return {'id': row.id, 'revision': row.revision, **row.data}

@router.put('/dossiers/{dossier_id}')
async def update_dossier(dossier_id: str, body: DossierUpdate, user=Depends(require_not_readonly), db=Depends(get_db)):
    data = dossier_data(body)
    result = await db.execute(update(WeddingDossier).where(WeddingDossier.id == dossier_id, WeddingDossier.user_id == user.id, WeddingDossier.revision == body.revision).values(data=data, revision=body.revision+1))
    if result.rowcount != 1:
        await db.rollback()
        raise HTTPException(409, 'Dossier indisponible ou version obsolète')
    db.add(WeddingDossierAudit(dossier_id=dossier_id, user_id=user.id, revision=body.revision+1, action='update'))
    await db.commit()
    return {'id': dossier_id, 'revision': body.revision+1, **data}


@router.get('/dossiers/{dossier_id}/audit')
async def dossier_audit(dossier_id: str, user=Depends(get_current_user), db=Depends(get_db)):
    await read_dossier(dossier_id, user, db)
    rows = (await db.execute(select(WeddingDossierAudit).where(WeddingDossierAudit.dossier_id == dossier_id, WeddingDossierAudit.user_id == user.id).order_by(WeddingDossierAudit.revision.desc()).limit(100))).scalars().all()
    return [{'revision': r.revision, 'action': r.action, 'created_at': r.created_at.isoformat() + 'Z'} for r in rows]

@router.get('/dossiers/{dossier_id}/reminder-candidates')
async def reminder_candidates(dossier_id: str, today: date, horizon: int = 7, user=Depends(get_current_user), db=Depends(get_db)):
    from app.wedding_automation import candidates
    data = await read_dossier(dossier_id, user, db)
    try:
        return candidates(dossier_id, data['revision'], data, today, horizon)
    except (ValueError, OverflowError) as exc:
        raise HTTPException(422, 'Date ou horizon invalide') from exc

@router.get('/dossiers/{dossier_id}/reminders')
async def stored_reminders(dossier_id: str, user=Depends(get_current_user), db=Depends(get_db)):
    import json
    from sqlalchemy import text
    from app.wedding_reminder_registry import DDL
    data = await read_dossier(dossier_id,user,db)
    await db.execute(text(DDL))
    rows = (await db.execute(text("SELECT payload FROM wedding_reminder_registry WHERE owner=:owner AND dossier=:dossier AND revision=:revision AND state='pending' ORDER BY reminder_key"),dict(owner=user.id,dossier=dossier_id,revision=data['revision']))).all()
    return [json.loads(row[0]) for row in rows]

class DossierRunRequest(BaseModel):
    revision: StrictInt = Field(ge=1)
    task_id: StrictInt = Field(ge=1, le=100)
    inputs: dict[str, StrictStr]
    version: StrictStr = Field(max_length=32)
    approved: StrictBool = False

@router.post('/dossiers/{dossier_id}/execute')
async def execute_dossier_mission(dossier_id: str, body: DossierRunRequest, user=Depends(require_not_readonly), db=Depends(get_db)):
    from app.agents import AGENT_REGISTRY
    from app.wedding_run import execute_prepared
    data = await read_dossier(dossier_id, user, db)
    if data['revision'] != body.revision:
        raise HTTPException(409, 'Version obsolète')
    try:
        mission = dispatch(date.fromisoformat(data['wedding_date']), data['options'], data['completed'], date.today(), body.task_id, body.inputs, body.version, body.approved)
    except (ValueError, OverflowError) as exc:
        raise HTTPException(422, 'Mission indisponible ou entrées invalides') from exc
    from sqlalchemy import text
    import json
    from app.wedding_mission_store import DDL, RESERVE, FINISH, identity
    owner = user.id
    key, context = identity(body.revision, mission)
    params = dict(owner=owner,dossier=dossier_id,key=key,revision=body.revision,task_id=body.task_id,context=context)
    await db.rollback()
    await db.execute(text(DDL))
    reserved = await db.execute(text(RESERVE), params)
    if reserved.rowcount != 1:
        await db.rollback()
        raise HTTPException(409, 'Mission déjà enregistrée ou révision obsolète; consulter le registre')
    await db.commit()
    try:
        result = await execute_prepared(mission, AGENT_REGISTRY)
        payload = json.dumps(result,ensure_ascii=False,allow_nan=False)
    except Exception as exc:
        await db.execute(text(FINISH),dict(params,state='uncertain',result=None))
        await db.commit()
        raise HTTPException(502, 'Exécution incertaine; contrôle manuel requis') from exc
    saved = await db.execute(text(FINISH),dict(params,state='awaiting_human_review',result=payload))
    if saved.rowcount != 1:
        await db.rollback()
        raise HTTPException(409, 'Résultat non enregistré; contrôle manuel requis')
    await db.commit()
    return {**result, 'mission_key':key,'dossier_id': dossier_id, 'revision': body.revision}

@router.get('/dossiers/{dossier_id}/missions')
async def list_missions(dossier_id: str, user=Depends(get_current_user), db=Depends(get_db)):
    from sqlalchemy import text
    import json
    from app.wedding_mission_store import DDL, READ
    await read_dossier(dossier_id,user,db)
    await db.execute(text(DDL))
    rows=(await db.execute(text(READ),dict(owner=user.id,dossier=dossier_id))).mappings().all()
    return [{**dict(r),'result':json.loads(r['result']) if r['result'] else None} for r in rows]

class MissionReview(BaseModel):
    accepted: StrictBool
    rating: StrictInt | None = Field(default=None, ge=1, le=5)
    correction: StrictStr = Field(default="", max_length=2000)

@router.post('/dossiers/{dossier_id}/missions/{mission_key}/review')
async def review_mission(dossier_id: str, mission_key: str, body: MissionReview, user=Depends(require_not_readonly), db=Depends(get_db)):
    from sqlalchemy import text
    from app.wedding_mission_store import DDL, REVIEW
    from app.wedding_feedback import FEEDBACK_DDL, INSERT_FEEDBACK, validate_feedback
    correction = validate_feedback(body.accepted, body.rating, body.correction)
    await read_dossier(dossier_id,user,db)
    await db.execute(text(DDL))
    state='accepted' if body.accepted else 'rejected'
    changed=await db.execute(text(REVIEW),dict(owner=user.id,dossier=dossier_id,key=mission_key,state=state))
    if changed.rowcount != 1:
        await db.rollback()
        raise HTTPException(409,'Mission indisponible, obsolète ou déjà évaluée')
    try:
        await db.execute(text(FEEDBACK_DDL))
        inserted = await db.execute(text(INSERT_FEEDBACK), dict(owner=user.id,dossier=dossier_id,key=mission_key,rating=body.rating,correction=correction))
        if inserted.rowcount != 1:
            raise RuntimeError('Feedback non enregistré')
        await db.commit()
    except Exception:
        await db.rollback()
        raise
    return {'mission_key':mission_key,'state':state,'completed':False}

@router.get('/dossiers/{dossier_id}/feedback')
async def list_feedback(dossier_id: str, user=Depends(get_current_user), db=Depends(get_db)):
    from sqlalchemy import text
    from app.wedding_mission_store import DDL
    from app.wedding_feedback import FEEDBACK_DDL, READ_FEEDBACK
    await read_dossier(dossier_id,user,db)
    await db.execute(text(DDL))
    await db.execute(text(FEEDBACK_DDL))
    rows = (await db.execute(text(READ_FEEDBACK),dict(owner=user.id,dossier=dossier_id))).mappings().all()
    return [dict(row) for row in rows]

class SequenceRequest(BaseModel):
    revision: StrictInt = Field(ge=1)
    missions: list[DossierRunRequest] = Field(min_length=1,max_length=8)
    approved: StrictBool = False

@router.post('/dossiers/{dossier_id}/sequence')
async def execute_sequence(dossier_id: str, body: SequenceRequest, user=Depends(require_not_readonly), db=Depends(get_db)):
    from app.agents import AGENT_REGISTRY
    from app.wedding_sequence_store import run_sequence, CheckpointConflict
    data = await read_dossier(dossier_id,user,db)
    owner = user.id
    if data['revision'] != body.revision:
        raise HTTPException(409,'Révision obsolète')
    try:
        if not body.approved or any(m.revision != body.revision or not m.approved for m in body.missions):
            raise ValueError('Validation explicite requise')
        missions = [dispatch(date.fromisoformat(data['wedding_date']),data['options'],data['completed'],date.today(),m.task_id,m.inputs,m.version,m.approved) for m in body.missions]
        await db.rollback()
        return await run_sequence(db,owner,dossier_id,body.revision,missions,AGENT_REGISTRY,approved=body.approved)
    except (ValueError,OverflowError) as exc:
        raise HTTPException(422,'Séquence invalide') from exc
    except CheckpointConflict as exc:
        raise HTTPException(409,'Séquence arrêtée; consulter le registre des missions') from exc

@router.get('/dossiers/{dossier_id}/learning-summary')
async def dossier_learning_summary(dossier_id: str, user=Depends(get_current_user), db=Depends(get_db)):
    from sqlalchemy import text
    from app.wedding_mission_store import DDL
    from app.wedding_feedback import FEEDBACK_DDL, READ_LEARNING, learning_summary
    await read_dossier(dossier_id,user,db)
    await db.execute(text(DDL))
    await db.execute(text(FEEDBACK_DDL))
    rows=(await db.execute(text(READ_LEARNING),dict(owner=user.id,dossier=dossier_id))).mappings().all()
    return learning_summary(rows)

@router.get('/dossiers/{dossier_id}/improvement-proposals')
async def dossier_improvement_proposals(dossier_id: str, user=Depends(get_current_user), db=Depends(get_db)):
    from sqlalchemy import text
    from app.agents import AGENT_REGISTRY
    from app.wedding_mission_store import DDL
    from app.wedding_feedback import FEEDBACK_DDL, READ_LEARNING
    from app.wedding_improvement import improvement_proposals
    await read_dossier(dossier_id,user,db)
    await db.execute(text(DDL))
    await db.execute(text(FEEDBACK_DDL))
    rows=(await db.execute(text(READ_LEARNING),dict(owner=user.id,dossier=dossier_id))).mappings().all()
    return improvement_proposals(rows,catalogue(),AGENT_REGISTRY)

class PromptRating(BaseModel):
    case_id: StrictStr = Field(min_length=1,max_length=128)
    baseline_rating: StrictInt = Field(ge=1,le=5)
    candidate_rating: StrictInt = Field(ge=1,le=5)

class PromptComparisonRequest(BaseModel):
    proposal_id: StrictStr = Field(pattern=r'^[a-f0-9]{64}$')
    cases: list[PromptRating] = Field(min_length=1,max_length=1000)

class PromptReviewRequest(BaseModel):
    decision: StrictStr = Field(pattern=r'^(accept_for_testing|reject)$')
    reason: StrictStr = Field(min_length=1,max_length=2000)

@router.post('/dossiers/{dossier_id}/prompt-comparisons')
async def create_prompt_comparison(dossier_id: str, body: PromptComparisonRequest, user=Depends(require_not_readonly), db=Depends(get_db)):
    from app.agents import AGENT_REGISTRY
    from app.agents.prompt_comparison_store import record
    proposals = await dossier_improvement_proposals(dossier_id,user,db)
    proposal = next((p for p in proposals if p['proposal_id']==body.proposal_id),None)
    if proposal is None:
        raise HTTPException(404,'Proposition introuvable ou obsolète')
    try:
        key = await record(db,user.id,dossier_id,proposal,AGENT_REGISTRY[proposal['agent_id']]._system_prompt(),[c.model_dump() for c in body.cases])
        await db.commit()
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(422,'Comparaison invalide') from exc
    return {'evidence_id':key,'activation_authorized':False}

@router.get('/dossiers/{dossier_id}/prompt-comparisons/{evidence_id}')
async def get_prompt_comparison(dossier_id: str, evidence_id: str, user=Depends(get_current_user), db=Depends(get_db)):
    from app.agents.prompt_comparison_store import read
    from app.agents.prompt_review_store import get_review
    await read_dossier(dossier_id,user,db)
    evidence = await read(db,user.id,dossier_id,evidence_id)
    if evidence is None:
        raise HTTPException(404,'Comparaison introuvable')
    return {'evidence':evidence,'review':await get_review(db,user.id,dossier_id,evidence_id),'activation_authorized':False}

@router.post('/dossiers/{dossier_id}/prompt-comparisons/{evidence_id}/review')
async def review_prompt_comparison(dossier_id: str, evidence_id: str, body: PromptReviewRequest, user=Depends(require_not_readonly), db=Depends(get_db)):
    from app.agents.prompt_review_store import review
    await read_dossier(dossier_id,user,db)
    try:
        result = await review(db,user.id,dossier_id,evidence_id,body.decision,body.reason)
        await db.commit()
        return result
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(409,'Décision impossible') from exc

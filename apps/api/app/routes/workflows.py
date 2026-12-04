from app.agents.workflow_optimizer import validate_steps, analyze_workflow, execute_steps, MAX_TASK
from pydantic import Field
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.exc import IntegrityError
from app.execution_identity import execution_identity
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from pydantic import BaseModel
from app.database import get_db
from app.models import Workflow, WorkflowRun, User, WorkflowApproval, WorkflowExecutionIdentity
from app.agents import AGENT_REGISTRY
from app.auth import get_current_user, require_not_readonly

router = APIRouter(prefix="/workflows", tags=["workflows"])


def _is_valid_step(step_id: str) -> bool:
    """Une étape est soit un agent, soit un skill builtin préfixé « skill: »."""
    if step_id.startswith("skill:"):
        from app.routes.skills import BUILTIN_RUNNERS
        return step_id.removeprefix("skill:") in BUILTIN_RUNNERS
    return step_id in AGENT_REGISTRY


async def _run_skill_step(slug: str, task: str) -> str:
    """Exécute un skill en injectant le texte dans son premier paramètre requis."""
    import inspect
    from app.routes.skills import BUILTIN_RUNNERS, BUILTIN_SKILLS
    runner = BUILTIN_RUNNERS[slug]
    spec_params = BUILTIN_SKILLS.get(slug, {}).get("params", [])
    target = next((p["name"] for p in spec_params if p.get("required")),
                  spec_params[0]["name"] if spec_params else "text")
    params = {target: task}
    # Compléter les autres paramètres requis avec leur valeur par défaut
    for p in spec_params:
        if p.get("required") and p["name"] != target and p.get("default"):
            params[p["name"]] = p["default"]
    if inspect.iscoroutinefunction(runner):
        return await runner(params)
    return runner(params)


class WorkflowStep(BaseModel):
    agent_id: str
    label: str = ""
    pass_output: bool = True  # inject previous result into next task


class WorkflowBody(BaseModel):
    name: str
    description: str = ""
    steps: list[WorkflowStep]


class WorkflowOut(BaseModel):
    id: int
    name: str
    description: str
    steps: list
    created_at: datetime

    model_config = {"from_attributes": True}


class RunBody(BaseModel):
    task: str = Field(min_length=1, max_length=MAX_TASK)


class StepResult(BaseModel):
    step: int
    agent_id: str
    label: str
    result: str
    error: str | None = None


class WorkflowRunOut(BaseModel):
    id: int
    workflow_id: int
    status: str
    input_task: str
    steps_results: list
    created_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


@router.get("/", response_model=list[WorkflowOut])
async def list_workflows(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Workflow).where(Workflow.user_id == current_user.id).order_by(Workflow.created_at.desc())
    )
    return result.scalars().all()


@router.post("/", response_model=WorkflowOut, status_code=201)
async def create_workflow(
    body: WorkflowBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_not_readonly),
):
    _validate_body(body)

    wf = Workflow(
        user_id=current_user.id,
        name=body.name.strip(),
        description=body.description,
        steps=[s.model_dump() for s in body.steps],
    )
    db.add(wf)
    await db.commit()
    await db.refresh(wf)
    return wf


@router.get("/{wf_id}", response_model=WorkflowOut)
async def get_workflow(
    wf_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Workflow).where(Workflow.id == wf_id, Workflow.user_id == current_user.id)
    )
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow non trouvé")
    return wf


@router.put("/{wf_id}", response_model=WorkflowOut)
async def update_workflow(
    wf_id: int,
    body: WorkflowBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_not_readonly),
):
    result = await db.execute(
        select(Workflow).where(Workflow.id == wf_id, Workflow.user_id == current_user.id)
    )
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow non trouvé")
    _validate_body(body)
    wf.name = body.name.strip()
    wf.description = body.description
    wf.steps = [s.model_dump() for s in body.steps]
    await db.commit()
    await db.refresh(wf)
    return wf


@router.delete("/{wf_id}", status_code=204)
async def delete_workflow(
    wf_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_not_readonly),
):
    result = await db.execute(
        select(Workflow).where(Workflow.id == wf_id, Workflow.user_id == current_user.id)
    )
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow non trouvé")
    await db.delete(wf)
    await db.commit()


@router.post("/{wf_id}/run", response_model=WorkflowRunOut)
async def run_workflow(
    wf_id: int,
    body: RunBody,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_not_readonly),
    idempotency_key: str | None = Header(default=None),
):
    result = await db.execute(
        select(Workflow).where(Workflow.id == wf_id, Workflow.user_id == current_user.id)
    )
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow non trouvé")

    if not body.task.strip():
        raise HTTPException(422, "Demande vide")
    try:
        validate_steps(wf.steps, _is_valid_step)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    owner_id = current_user.id
    identity = None
    if idempotency_key is not None:
        try:
            digest = execution_identity(idempotency_key, wf_id, body.task, wf.steps)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        identity = (owner_id, wf_id, idempotency_key)

    async def existing_run():
        record = await db.get(WorkflowExecutionIdentity, identity)
        if record is None:
            return None
        if record.digest != digest:
            raise HTTPException(409, 'Clé déjà utilisée pour une autre demande')
        existing = await db.get(WorkflowRun, record.run_id)
        if existing is None or existing.workflow_id != wf_id:
            raise HTTPException(409, 'Historique indisponible : aucune relance automatique')
        return existing

    if identity is not None:
        existing = await existing_run()
        if existing is not None:
            return existing
    run = WorkflowRun(workflow_id=wf_id, input_task=body.task, steps_results=[])
    db.add(run)
    try:
        await db.flush()
        if identity is not None:
            db.add(WorkflowExecutionIdentity(user_id=owner_id, workflow_id=wf_id,
                key=idempotency_key, digest=digest, run_id=run.id))
        await db.commit()
    except IntegrityError:
        await db.rollback()
        if identity is not None:
            existing = await existing_run()
            if existing is not None:
                return existing
        raise
    await db.refresh(run)

    async def invoke(agent_id, task):
        if agent_id.startswith("skill:"):
            return await _run_skill_step(agent_id.removeprefix("skill:"), task)
        out = await AGENT_REGISTRY[agent_id].run(task)
        return out.get("result") if isinstance(out, dict) else None

    async def checkpoint(results, status):
        run.steps_results = results
        run.status = status
        if status != "running":
            run.completed_at = datetime.utcnow()
        await db.commit()

    async def before_step(results, marker):
        await checkpoint(results + [marker], "running")

    await execute_steps(wf.steps, body.task, invoke, checkpoint, before_step=before_step)
    await db.refresh(run)
    return run


class WeddingSelection(BaseModel):
    id: str
    version: str
    inputs: dict[str, str]


class WeddingRunBody(RunBody):
    approval_id: str | None = None
    knowledge_ids: list[str] = Field(default_factory=list, max_length=8)
    dynamic_ids: list[str] = Field(default_factory=list, max_length=6)
    skills: dict[int, WeddingSelection] = Field(default_factory=dict)


async def _wedding_snapshot(wf_id, body, db, current_user):
    from app.routes.knowledge import latest
    from app.knowledge_context import build_context
    from app.dynamic_context import build_dynamic_context
    from app.wedding_workflows import prepare_run
    wf = await get_workflow(wf_id, db, current_user)
    async def load(ids):
        rows = []
        for eid in ids:
            row = await latest(db, current_user.id, eid)
            if row: rows.append(row.data)
        return rows
    try:
        validate_steps(wf.steps, lambda a: a.startswith('wedding_') and a in AGENT_REGISTRY)
        if not body.task.strip(): raise ValueError('Demande vide')
        k = build_context(await load(body.knowledge_ids), body.knowledge_ids)
        d = build_dynamic_context(await load(body.dynamic_ids), body.dynamic_ids)
        contexts = prepare_run(wf.steps, {i:s.model_dump() for i,s in body.skills.items()},
            {r['id']:r for r in k}, {r['id']:r for r in d}, True)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return wf, contexts


@router.post("/{wf_id}/approvals")
async def request_approval(wf_id: int, body: WeddingRunBody,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(require_not_readonly)):
    from uuid import uuid4
    from datetime import timedelta
    from app.supervision import fingerprint, utc_now
    wf, contexts = await _wedding_snapshot(wf_id, body, db, current_user)
    now = utc_now()
    snapshot = dict(task=body.task, steps=wf.steps, contexts=contexts)
    row = WorkflowApproval(id=str(uuid4()), user_id=current_user.id, workflow_id=wf_id,
        digest=fingerprint(wf_id, body.task, wf.steps, contexts), snapshot=snapshot,
        status='pending', created_at=now, expires_at=now+timedelta(hours=1))
    db.add(row)
    await db.commit()
    return {"id": row.id, "status": row.status, "snapshot": snapshot, "expires_at": row.expires_at}


@router.get("/{wf_id}/approvals")
async def list_approvals(wf_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    await get_workflow(wf_id, db, current_user)
    rows = await db.execute(select(WorkflowApproval).where(WorkflowApproval.workflow_id == wf_id,
        WorkflowApproval.user_id == current_user.id).order_by(WorkflowApproval.created_at.desc()).limit(100))
    return [dict(id=r.id, status=r.status, snapshot=r.snapshot, expires_at=r.expires_at,
        decided_at=r.decided_at, consumed_at=r.consumed_at) for r in rows.scalars()]


class ApprovalDecision(BaseModel):
    approve: bool


@router.post("/{wf_id}/approvals/{approval_id}/decision")
async def decide_approval(wf_id: int, approval_id: str, body: ApprovalDecision,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(require_not_readonly)):
    from app.supervision import utc_now
    await get_workflow(wf_id, db, current_user)
    now = utc_now()
    status = 'approved' if body.approve else 'rejected'
    result = await db.execute(update(WorkflowApproval).where(WorkflowApproval.id == approval_id,
        WorkflowApproval.user_id == current_user.id, WorkflowApproval.workflow_id == wf_id,
        WorkflowApproval.status == 'pending', WorkflowApproval.expires_at > now).values(status=status, decided_at=now))
    if result.rowcount != 1:
        await db.rollback()
        raise HTTPException(409, 'Approbation indisponible')
    await db.commit()
    return {'id': approval_id, 'status': status}


@router.post("/{wf_id}/wedding-run", response_model=WorkflowRunOut)
async def run_wedding_workflow(wf_id: int, body: WeddingRunBody,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(require_not_readonly)):
    from app.supervision import fingerprint, utc_now
    wf, contexts = await _wedding_snapshot(wf_id, body, db, current_user)
    now = utc_now()
    digest = fingerprint(wf_id, body.task, wf.steps, contexts)
    result = await db.execute(update(WorkflowApproval).where(WorkflowApproval.id == body.approval_id,
        WorkflowApproval.user_id == current_user.id, WorkflowApproval.workflow_id == wf_id,
        WorkflowApproval.status == 'approved', WorkflowApproval.digest == digest,
        WorkflowApproval.expires_at > now).values(status='consumed', consumed_at=now))
    if result.rowcount != 1:
        await db.rollback()
        raise HTTPException(409, 'Approbation valide et non utilisée requise')
    run = WorkflowRun(workflow_id=wf_id, input_task=body.task, steps_results=[])
    db.add(run)
    await db.commit()
    await db.refresh(run)
    index = 0
    async def invoke(agent_id, task):
        nonlocal index
        ctx = contexts[index]
        index += 1
        out = await AGENT_REGISTRY[agent_id].run(task, ctx)
        return out.get('result') if isinstance(out, dict) else None
    async def checkpoint(results, status):
        for i, row in enumerate(results):
            ctx = contexts[i]
            row['sources'] = [{k:r[k] for k in ('id','version')} for r in ctx['validated_knowledge'] + ctx['dynamic_context']]
            if 'wedding_skill' in ctx:
                row['skill'] = {k:ctx['wedding_skill'][k] for k in ('id','version')}
        run.steps_results = [dict(r) for r in results]
        run.status = status
        if status != 'running': run.completed_at = datetime.utcnow()
        await db.commit()
    async def before_step(results, marker):
        await checkpoint(results + [marker], "running")

    await execute_steps(wf.steps, body.task, invoke, checkpoint, before_step=before_step)
    await db.refresh(run)
    return run


@router.get("/{wf_id}/runs", response_model=list[WorkflowRunOut])
async def list_runs(wf_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    await get_workflow(wf_id, db, current_user)
    result = await db.execute(
        select(WorkflowRun).where(WorkflowRun.workflow_id == wf_id).order_by(WorkflowRun.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{wf_id}/export")
async def export_workflow(
    wf_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Workflow).where(Workflow.id == wf_id, Workflow.user_id == current_user.id)
    )
    wf = result.scalar_one_or_none()
    if not wf:
        raise HTTPException(404, "Workflow non trouvé")
    return {
        "orion_workflow_version": "1.0",
        "name": wf.name,
        "description": wf.description,
        "steps": wf.steps,
        "exported_at": datetime.utcnow().isoformat(),
    }


class WorkflowImport(BaseModel):
    orion_workflow_version: str = "1.0"
    name: str
    description: str = ""
    steps: list[WorkflowStep]


@router.post("/import")
async def import_workflow(
    body: WorkflowImport,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_not_readonly),
):
    _validate_body(body)
    wf = Workflow(
        user_id=current_user.id,
        name=body.name.strip(),
        description=body.description,
        steps=[s.model_dump() for s in body.steps],
    )
    db.add(wf)
    await db.commit()
    await db.refresh(wf)
    return {"id": wf.id, "name": wf.name, "description": wf.description, "steps": wf.steps}


def _validate_body(body):
    if not body.name.strip():
        raise HTTPException(422, "Nom vide")
    try:
        validate_steps([s.model_dump() for s in body.steps], _is_valid_step)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.get("/{wf_id}/optimization")
async def optimize_workflow(wf_id: int, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    wf = await get_workflow(wf_id, db, current_user)
    try:
        validate_steps(wf.steps, _is_valid_step)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    rows = await db.execute(select(WorkflowRun).where(WorkflowRun.workflow_id == wf_id).order_by(WorkflowRun.id.desc()).limit(100))
    return analyze_workflow(wf.steps, [{"steps_results": r.steps_results} for r in rows.scalars()])


class AdaptiveRequest(BaseModel):
    task: str = Field(min_length=1, max_length=16000)


@router.post('/adaptive/preview')
async def adaptive_preview(body: AdaptiveRequest, current_user: User = Depends(get_current_user)):
    from app.agents.adaptive import propose
    from app import llm
    catalog = {key: agent.description for key, agent in AGENT_REGISTRY.items()}
    try:
        return await propose(body.task, catalog, llm.chat)
    except Exception:
        raise HTTPException(422, 'Impossible de produire un plan valide') from None


@router.get('/{wf_id}/runs/{run_id}/recovery')
async def inspect_recovery(wf_id: int, run_id: int,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    from app.execution_recovery import recovery_diagnostic
    wf = await get_workflow(wf_id, db, current_user)
    result = await db.execute(select(WorkflowRun).where(
        WorkflowRun.id == run_id, WorkflowRun.workflow_id == wf_id))
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(404, 'Exécution introuvable')
    return {'run_id': run.id, **recovery_diagnostic(wf.steps, run.steps_results,
        run.status, run.created_at, datetime.utcnow())}

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func, and_
from sqlalchemy.exc import IntegrityError
from app.database import get_db
from app.auth import get_current_user, require_not_readonly
from app.models import KnowledgeRevision as K
from app.knowledge import revision, TYPES, RELATIONS

router = APIRouter(prefix='/knowledge', tags=['knowledge'])
class Relation(BaseModel):
    type: str
    target: str = Field(max_length=36)
class Entry(BaseModel):
    kind: str
    title: str
    content: str
    source: str
    relations: list[Relation] = Field(default_factory=list)
    expected_version: int | None = None
    observed_at: str | None = Field(default=None, max_length=40)

async def latest(db, uid, eid):
    return (await db.execute(select(K).where(K.user_id==uid,K.entity_id==eid).order_by(K.version.desc()).limit(1))).scalar_one_or_none()

async def save(db, uid, data):
    db.add(K(user_id=uid,entity_id=data['id'],version=data['version'],data=data))
    try: await db.commit()
    except IntegrityError:
        await db.rollback(); raise HTTPException(409,'Version concurrente')
    return data

@router.get('/ontology')
async def ontology(user=Depends(get_current_user)):
    return {'version':1,'types':sorted(TYPES),'relations':sorted(RELATIONS)}

@router.get('/')
async def entries(q: str='', offset: int=Query(0,ge=0), limit: int=Query(30,ge=1,le=100), db=Depends(get_db), user=Depends(get_current_user)):
    sub=select(K.entity_id,func.max(K.version).label('v')).where(K.user_id==user.id).group_by(K.entity_id).subquery()
    stmt=select(K).join(sub,and_(K.entity_id==sub.c.entity_id,K.version==sub.c.v)).where(K.user_id==user.id)
    if len(q)>100: raise HTTPException(422,'Recherche trop longue')
    if q: stmt=stmt.where(K.data['title'].as_string().icontains(q,autoescape=True) | K.data['content'].as_string().icontains(q,autoescape=True))
    rows=(await db.execute(stmt.order_by(K.entity_id).offset(offset).limit(limit))).scalars()
    return [r.data for r in rows]

@router.get('/{eid}/history')
async def history(eid:str, offset:int=Query(0,ge=0), db=Depends(get_db),user=Depends(get_current_user)):
    rows=(await db.execute(select(K).where(K.user_id==user.id,K.entity_id==eid).order_by(K.version.desc()).offset(offset).limit(100))).scalars().all()
    if not rows: raise HTTPException(404,'Connaissance inconnue')
    return [r.data for r in rows]

async def write(body,db,user,old=None):
    if old and body.expected_version!=old.version: raise HTTPException(409,'Version obsolète')
    rel=[r.model_dump() for r in body.relations]
    try: data=revision(body.kind,body.title,body.content,body.source,old.data if old else None,rel)
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc
    if body.observed_at is not None:
        from datetime import datetime, timezone
        try:
            observed = datetime.fromisoformat(body.observed_at)
            if observed.tzinfo is None or observed > datetime.now(timezone.utc): raise ValueError()
        except ValueError:
            raise HTTPException(422, "Date source invalide")
        data["observed_at"] = observed.isoformat()
    for r in rel:
        if r['target']==data['id'] or not await latest(db,user.id,r['target']): raise HTTPException(422,'Relation inconnue ou réflexive')
    return await save(db,user.id,data)

@router.post('/')
async def create(body:Entry,db=Depends(get_db),user=Depends(require_not_readonly)):
    return await write(body,db,user)

@router.put('/{eid}')
async def update(eid:str,body:Entry,db=Depends(get_db),user=Depends(require_not_readonly)):
    old=await latest(db,user.id,eid)
    if not old: raise HTTPException(404,'Connaissance inconnue')
    return await write(body,db,user,old)

@router.post('/{eid}/validate/{version}')
async def validate(eid:str,version:int,db=Depends(get_db),user=Depends(require_not_readonly)):
    old=await latest(db,user.id,eid)
    if not old: raise HTTPException(404,'Connaissance inconnue')
    if old.version!=version: raise HTTPException(409,'Version obsolète')
    from datetime import datetime, timezone
    return await save(db,user.id,{**old.data,'version':version+1,'validated':True,'created_at':datetime.now(timezone.utc).isoformat()})

@router.get('/catalog/wedding')
async def wedding_catalog(domain: str | None=None, agent_id: str | None=None, user=Depends(get_current_user)):
    from app.wedding_knowledge import catalog
    return catalog(domain,agent_id)

@router.post('/catalog/wedding/{code}/import')
async def import_wedding(code: str, db=Depends(get_db), user=Depends(require_not_readonly)):
    from app.wedding_knowledge import catalog
    item=next((r for r in catalog() if r['id']==code),None)
    if item is None: raise HTTPException(404,'Fiche inconnue')
    data=revision('Knowledge',f"{code} — {item['title']}",item['content'],item['source'])
    return await save(db,user.id,data)

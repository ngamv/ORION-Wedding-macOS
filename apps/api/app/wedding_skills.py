"""Versioned advisory skill catalogue; explicit selection, no external tools."""
import json
from pathlib import Path

def catalog(agent_id=None):
    rows=json.loads(Path(__file__).with_name('wedding_skills.json').read_text(encoding='utf-8'))
    return [r for r in rows if agent_id is None or r['agent_id']==agent_id]

def prepare(skill_id, agent_id, inputs, version, approved):
    row=next((r for r in catalog(agent_id) if r['id']==skill_id),None)
    if not row or version!=row['version'] or approved is not True:
        raise ValueError('Skill, agent, version ou validation incompatible')
    if not isinstance(inputs,dict) or set(inputs)!=set(row['required_inputs']):
        raise ValueError('Entrées requises incorrectes')
    if any(not isinstance(v,str) or not v.strip() or len(v)>4000 for v in inputs.values()) or sum(map(len,inputs.values()))>12000:
        raise ValueError('Entrées vides ou trop longues')
    return {'id':row['id'],'version':version,'agent_id':agent_id,'inputs':dict(inputs),'procedure':row['procedure'],'acceptance':row['acceptance'],'deliverable':row['deliverable'],'status':'approved_for_this_task_only','external_actions':False}

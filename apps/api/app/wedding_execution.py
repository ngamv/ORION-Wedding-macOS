"""Deterministic advisory dispatch. No external actions or completion inference."""
from datetime import date
from app.wedding_tasks import plan, pending
from app.wedding_skills import catalog, prepare

OPTIONS = {'religieuse','laique','lune_de_miel','contrat_mariage'}

def queue(wedding_date, options, completed, today, horizon=7):
    if not isinstance(options, dict) or set(options)-OPTIONS:
        raise ValueError('Option inconnue')
    if type(today) is not date or type(horizon) is not int or not 0 <= horizon <= 365:
        raise ValueError('Horizon ou date invalide')
    rows = plan(wedding_date, options)
    ids = {r['id'] for r in rows}
    if not isinstance(completed, (list, tuple, set)) or any(type(i) is not int or i not in ids for i in completed):
        raise ValueError('Tâche terminée inconnue')
    done = set(completed)
    if any(r['id'] in done and not set(r['dependencies']) <= done for r in rows):
        raise ValueError('Historique incohérent')
    result=[]
    for r in pending(rows, done, today):
        days=(date.fromisoformat(r['due_date'])-today).days
        if days <= horizon:
            result.append({**r,'days_remaining':days,'state':'blocked' if r['blocked'] else 'ready_for_review','missing_dependencies':sorted(set(r['dependencies'])-done)})
    return sorted(result,key=lambda r:(r['blocked'],r['priority']!='essentielle',r['due_date'],r['id']))

def dispatch(wedding_date, options, completed, today, task_id, inputs, version, approved):
    if type(task_id) is not int:
        raise ValueError('Identifiant invalide')
    row=next((r for r in queue(wedding_date,options,completed,today,365) if r['id']==task_id),None)
    if not row or row['blocked']:
        raise ValueError('Tâche indisponible ou bloquée')
    skill=prepare(row['skill_id'],row['agent_id'],inputs,version,approved)
    return {'task_id':task_id,'agent_id':row['agent_id'],'task':row['title'],'guidance':row['operational_guidance'],'due_date':row['due_date'],'skill':skill,'official_review_required':row['official_review_required'],'external_connector':row['external_connector'],'external_actions':False,'completion_requires_human':True}

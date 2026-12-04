"""Explicitly approved, advisory workflow context; no external skill runners."""
from app.wedding_skills import prepare


def prepare_run(steps, selections, knowledge, dynamic, approved):
    if approved is not True or not steps or any(not s['agent_id'].startswith('wedding_') for s in steps):
        raise ValueError('Workflow Wedding consultatif et validation requis')
    if set(knowledge) & set(dynamic):
        raise ValueError('Sélections redondantes')
    if any(type(i) is not int or i < 0 or i >= len(steps) for i in selections):
        raise ValueError('Étape inconnue')
    contexts=[]
    for i, step in enumerate(steps):
        ctx={'validated_knowledge': list(knowledge.values()), 'dynamic_context': list(dynamic.values())}
        if i in selections:
            s=selections[i]
            ctx['wedding_skill']=prepare(s['id'],step['agent_id'],s['inputs'],s['version'],approved)
        contexts.append(ctx)
    return contexts

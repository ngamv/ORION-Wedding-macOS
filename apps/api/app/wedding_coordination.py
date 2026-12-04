"""Advisory sequential coordination; no automatic replay or task completion."""
from app.wedding_run import execute_prepared

async def coordinate(missions, registry, *, approved, checkpoint):
    if approved is not True or not isinstance(missions, list) or not 1 <= len(missions) <= 8:
        raise ValueError('Validation et 1 à 8 missions requises')
    ids = [m['task_id'] for m in missions]
    if len(set(ids)) != len(ids):
        raise ValueError('Mission en double')
    for m in missions:
        a = registry.get(m['agent_id'])
        if a is None or a.category != 'wedding' or a.tool_slugs != ():
            raise ValueError('Agent non autorisé')
    results = []
    for m in missions:
        await checkpoint(m['task_id'], 'running', None)
        try:
            result = await execute_prepared(m, registry, previous=results)
        except Exception:
            await checkpoint(m['task_id'], 'uncertain', None)
            return {'state':'manual_review', 'results':results, 'completed':False}
        await checkpoint(m['task_id'], 'awaiting_human_review', result)
        results.append(result)
    return {'state':'awaiting_human_review', 'results':results, 'completed':False}

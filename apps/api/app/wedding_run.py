"""Explicit advisory execution; no tools, no automatic completion."""
from app.agents.quality import assess_output
from app.wedding_knowledge_context import select_drafts

async def execute_prepared(mission, registry, *, previous=()):
    agent = registry.get(mission['agent_id'])
    if agent is None or agent.category != 'wedding' or agent.tool_slugs != ():
        raise ValueError('Agent Wedding indisponible ou non autorisé')
    drafts = select_drafts(mission['agent_id'], mission['task'], mission['guidance'])
    result = await agent.run(mission['task'], {'knowledge_policy': 'Brouillons non vérifiés : pistes méthodologiques uniquement, jamais preuves. Signaler les inconnues et vérifier les faits avant validation.', 'knowledge_drafts': drafts, 'wedding_skill': mission['skill'], 'guidance': mission['guidance'], 'due_date': mission['due_date'], 'official_review_required': mission['official_review_required'], 'previous_unvalidated_drafts': [{'task_id': r['task_id'], 'agent_id': r['agent_id'], 'result': r['result'][:2000], 'truncated': len(r['result']) > 2000, 'human_validated': False} for r in previous[-3:]]})
    output = result.get('result')
    quality = assess_output(output)
    if quality['issues']:
        raise ValueError('Livrable invalide')
    return {'task_id': mission['task_id'], 'agent_id': mission['agent_id'], 'result': output, 'quality': quality, 'knowledge_drafts_used': [{k: d[k] for k in ('id','version','source','verified')} for d in drafts], 'state': 'awaiting_human_review', 'external_actions': False, 'completed': False}

"""Read-only, dossier-scoped prompt proposals; no activation or causal inference."""
from app.agents.prompt_optimizer import propose_prompt
from app.wedding_feedback import learning_summary


def improvement_proposals(rows, tasks, registry):
    by_task = {task['id']: task for task in tasks}
    proposals = []
    for signal in learning_summary(rows):
        if not signal['review_recommended']:
            continue
        task = by_task.get(signal['task_id'])
        agent = registry.get(task['agent_id']) if task else None
        if agent is None or agent.category != 'wedding' or agent.tool_slugs != ():
            continue
        # Only a generic quality rule: ratings do not identify a root cause.
        original = agent._system_prompt()
        proposal = propose_prompt(task['agent_id'], original,
                                  {'quality_review_requested': True})
        proposals.append({**proposal, 'task_id': task['id'],
                          'signal': signal, 'agent_mapping': 'current_catalogue',
                          'cause_established': False, 'performance_improvement_verified': False})
    return proposals

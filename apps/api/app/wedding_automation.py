"""Read-only reminder candidates, derived from a persisted dossier. No delivery."""
from datetime import date
from app.wedding_execution import queue

def candidates(dossier_id, revision, data, today, horizon=7):
    if type(revision) is not int or revision < 1:
        raise ValueError('Révision invalide')
    rows = queue(date.fromisoformat(data['wedding_date']), data['options'], data['completed'], today, horizon)
    result = []
    for row in rows:
        kind = 'blocked' if row['blocked'] else 'overdue' if row['overdue'] else 'upcoming'
        result.append({'key': f"{dossier_id}:{row['id']}:{row['due_date']}:{kind}",
                       'revision': revision, 'task_id': row['id'], 'title': row['title'],
                       'due_date': row['due_date'], 'kind': kind, 'agent_id': row['agent_id'],
                       'missing_dependencies': row['missing_dependencies'],
                       'delivery_state': 'not_sent', 'requires_human_review': True})
    return result

"""Pure dossier validation; persistence is handled by the authenticated API."""
from datetime import date
from app.wedding_execution import queue
from app.wedding_tasks import plan

def snapshot(wedding_date, options, completed):
    queue(wedding_date, options, completed, wedding_date, 0)
    if len(set(completed)) != len(completed):
        raise ValueError('Doublons')
    return {'wedding_date': wedding_date.isoformat(), 'options': dict(options), 'completed': sorted(completed), 'tasks': plan(wedding_date, options)}

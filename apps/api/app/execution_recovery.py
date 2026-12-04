"""Conservative recovery classification; never replay an uncertain step."""
from app.agents.workflow_optimizer import resume_prefix


def recovery_state(steps, rows, status):
    if status not in ('running', 'completed', 'failed'):
        raise ValueError('Statut inconnu')
    if not isinstance(rows, list) or len(rows) > len(steps):
        raise ValueError('Historique invalide')
    if rows and isinstance(rows[-1], dict) and rows[-1].get('error') == 'ExecutionUncertain':
        prefix = resume_prefix(steps, rows[:-1])
        last = rows[-1]
        i = len(prefix)
        if status != 'running' or i >= len(steps) or last.get('step') != i or last.get('agent_id') != steps[i]['agent_id']:
            raise ValueError('Marqueur incohérent')
        return {'state': 'manual_review', 'next_step': i}
    if status == 'failed':
        return {'state': 'manual_review', 'next_step': None}
    prefix = resume_prefix(steps, rows)
    if status == 'completed' and len(prefix) != len(steps):
        raise ValueError('Historique incomplet')
    return {'state': 'completed' if status == 'completed' else 'manual_review', 'next_step': None}


def recovery_diagnostic(steps, rows, status, created_at, now, threshold_seconds=1800):
    """Read-only diagnostic. Age is not a heartbeat or proof of a crash."""
    from datetime import timezone
    if threshold_seconds <= 0:
        raise ValueError('Seuil invalide')
    def utc(value):
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
    age = max(0, int((utc(now)-utc(created_at)).total_seconds()))
    try:
        result = recovery_state(steps, rows, status)
    except (ValueError, KeyError, TypeError):
        result = {'state': 'manual_review', 'next_step': None, 'history_invalid': True}
    return {**result, 'age_seconds': age,
            'potentially_stalled': status == 'running' and age >= threshold_seconds,
            'automatic_replay_allowed': False}

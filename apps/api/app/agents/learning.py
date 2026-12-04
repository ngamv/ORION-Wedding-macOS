"""Supervised feedback. Never executes corrections or rewrites prompts."""
from datetime import datetime, timezone
from .quality import assess_output


def require_quality(result):
    quality = assess_output(result.get('result'))
    result['quality'] = quality
    if quality['issues']:
        raise ValueError('Contrôle qualité : ' + ', '.join(quality['issues']))
    return result


def record_feedback(output, rating, correction, approved):
    if not isinstance(output, dict) or not isinstance(output.get('result'), str):
        raise ValueError('Aucun livrable à évaluer')
    if type(rating) is not int or not 1 <= rating <= 5:
        raise ValueError('Note attendue : 1 à 5')
    if not isinstance(correction, str) or len(correction) > 4000:
        raise ValueError('Correction limitée à 4000 caractères')
    if type(approved) is not bool:
        raise ValueError('Validation booléenne requise')
    quality = assess_output(output['result'])
    if approved and quality['issues']:
        raise ValueError('Livrable invalide : validation impossible')
    history = list(output.get('feedback_history', []))
    if len(history) >= 100:
        raise ValueError('Limite de 100 évaluations par tâche atteinte')
    history.append({'rating': rating, 'correction': correction, 'approved': approved,
                    'created_at': datetime.now(timezone.utc).isoformat()})
    quality['human_validated'] = approved
    return {**output, 'quality': quality, 'feedback_history': history}

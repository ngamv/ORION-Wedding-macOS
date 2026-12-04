"""Deterministic, read-only prompt proposals. No execution or activation."""
import hashlib
import json

RULES = {
    'verification': 'Vérifie les calculs, la cohérence des données et les totaux avant livraison. Signale les données manquantes.',
    'quality': 'Relis le livrable selon la demande initiale et distingue les faits vérifiés des hypothèses.',
    'failure': 'En cas de résultat indisponible, signale explicitement la limite et ne fabrique pas de résultat.',
}

def digest(value):
    return hashlib.sha256(value.encode('utf-8')).hexdigest()

def propose_prompt(agent_id, original, report):
    if not isinstance(original, str) or not original.strip():
        raise ValueError('Prompt initial indisponible')
    keys = []
    if report.get('recurring_corrections'):
        keys.append('verification')
    if report.get('quality_review_requested') is True or (report.get('reviewed_tasks', 0) >= 3 and (report.get('mean_human_rating') or 0) < 4):
        keys.append('quality')
    if report.get('failed', 0):
        keys.append('failure')
    additions = [RULES[k] for k in keys if RULES[k] not in original]
    candidate = original + '\n\n' + '\n'.join(additions) if additions else original
    baseline = digest(original)
    candidate_hash = digest(candidate)
    proposal_id = digest(json.dumps([agent_id, baseline, candidate_hash], ensure_ascii=False))
    return {'agent_id': agent_id, 'proposal_id': proposal_id, 'baseline_sha256': baseline,
            'candidate_sha256': candidate_hash, 'candidate_prompt': candidate,
            'additions': additions, 'status': 'draft' if additions else 'no_change',
            'human_validation_required': True, 'activated': False,
            'comparison': {'original_preserved': candidate.startswith(original),
                           'added_characters': len(candidate)-len(original),
                           'behavioral_tested': False},
            'rollback_reference': baseline}

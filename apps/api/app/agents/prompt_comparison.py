"""Offline paired evaluation gate. Never activates prompts or asserts real-world efficacy."""
from app.agents.prompt_optimizer import digest


def compare(proposal, original, cases):
    if digest(original) != proposal['baseline_sha256'] or digest(proposal['candidate_prompt']) != proposal['candidate_sha256']:
        raise ValueError('Empreinte invalide')
    if proposal['baseline_sha256'] == proposal['candidate_sha256']:
        raise ValueError('Aucune modification à comparer')
    seen = set()
    deltas = []
    for case in cases:
        key = case['case_id']
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError('Cas invalide ou dupliqué')
        seen.add(key)
        a, b = case['baseline_rating'], case['candidate_rating']
        if any(type(x) is not int or not 1 <= x <= 5 for x in (a,b)):
            raise ValueError('Note invalide')
        deltas.append(b-a)
    eligible = len(deltas) >= 5 and min(deltas) >= 0 and sum(deltas) > 0
    return {'proposal_id': proposal['proposal_id'], 'cases': len(deltas),
            'improved': sum(d>0 for d in deltas), 'regressed': sum(d<0 for d in deltas),
            'mean_delta': sum(deltas)/len(deltas) if deltas else None,
            'eligible_for_human_review': eligible, 'activated': False,
            'evidence': 'supplied_paired_ratings', 'behavioral_tested': False}

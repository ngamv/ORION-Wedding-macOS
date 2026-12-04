"""Read-only, supervised agent evaluation; no automatic prompt changes."""
from collections import defaultdict, Counter


def evaluate_tasks(rows):
    groups = defaultdict(list)
    for row in rows:
        output = row.get('output') or {}
        agent = output.get('routed_to') or row['agent_id']
        groups[agent].append((row['status'], output))
    reports = []
    for agent, tasks in sorted(groups.items()):
        ratings, approvals, corrections = [], [], Counter()
        completed = failed = 0
        for status, output in tasks:
            completed += status == 'completed'
            failed += status == 'failed'
            history = output.get('feedback_history') or []
            if status != 'completed' or not history:
                continue
            latest = history[-1]
            rating = latest.get('rating')
            if type(rating) is not int or not 1 <= rating <= 5:
                continue
            ratings.append(rating)
            approvals.append(latest.get('approved') is True)
            correction = latest.get('correction', '')
            if isinstance(correction, str) and correction.strip() and (rating <= 3 or not approvals[-1]):
                corrections[' '.join(correction.casefold().split())] += 1
        proposals = []
        if failed:
            proposals.append('Examiner les échecs techniques et ajouter des tests de régression.')
        if len(ratings) >= 3 and sum(ratings)/len(ratings) < 4:
            proposals.append('Relire les instructions et tester une variante sur des cas validés.')
        recurring = [{'correction': k, 'tasks': v} for k,v in corrections.most_common(5) if v >= 2]
        if recurring:
            proposals.append('Traiter les corrections récurrentes dans une proposition versionnée.')
        reports.append({'agent_id': agent, 'tasks': len(tasks), 'completed': completed, 'failed': failed,
                        'technical_success_rate': round(completed/(completed+failed), 3) if completed+failed else None,
                        'reviewed_tasks': len(ratings), 'mean_human_rating': round(sum(ratings)/len(ratings),2) if ratings else None,
                        'human_approval_rate': round(sum(approvals)/len(approvals),3) if approvals else None,
                        'recurring_corrections': recurring, 'proposals': proposals,
                        'human_validation_required': True})
    return reports

"""Bounded advisory retrieval; drafts are never treated as evidence."""
import re
from app.wedding_knowledge import catalog

def tokens(value):
    return set(re.findall(r'[^\W\d_]{3,}', value.casefold()))

def select_drafts(agent_id, task, guidance):
    query = tokens(task + ' ' + guidance)
    ranked = []
    for row in catalog(agent_id=agent_id):
        if row['status'] != 'draft':
            continue
        score = 3 * len(query & tokens(row['title'])) + len(query & tokens(row['content']))
        if score:
            ranked.append((score, row))
    ranked.sort(key=lambda pair: (-pair[0], pair[1]['id']))
    return [{**{k: row[k] for k in ('id','title','source','status','version')},
             'content': row['content'][:1000], 'verified': False}
            for _, row in ranked[:3]]

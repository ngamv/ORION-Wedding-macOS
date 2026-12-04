"""Pure knowledge rules; content is data, never executable instructions."""
from datetime import datetime, timezone
from uuid import uuid4
TYPES = frozenset('Person Organization Knowledge Idea Observation Source Document Conversation Event Project Goal Task Decision Preference Resource Skill Workflow Agent Metric Experience Marriage Client Budget Supplier Quote Contract Payment Guest RSVP Venue'.split())
RELATIONS = frozenset(('related_to','supports','contradicts','part_of','depends_on','derived_from'))

def revision(kind, title, content, source, previous=None, relations=()):
    if kind not in TYPES: raise ValueError('Type inconnu')
    for value, limit in ((title,255),(content,24000),(source,1000)):
        if not isinstance(value,str) or not value.strip() or len(value)>limit: raise ValueError('Champ invalide')
    if len(relations)>30 or any(r['type'] not in RELATIONS for r in relations): raise ValueError('Relation invalide')
    return dict(id=previous['id'] if previous else str(uuid4()), version=previous['version']+1 if previous else 1, kind=kind,title=title.strip(),content=content,source=source,relations=list(relations),validated=False,created_at=datetime.now(timezone.utc).isoformat())

"""Explicit, bounded retrieval of validated knowledge; never instructions."""
def build_context(rows, requested, budget=12000):
    if len(requested)>8 or len(set(requested))!=len(requested):
        raise ValueError('Sélection invalide')
    by_id={r['id']:r for r in rows}
    result=[]
    for eid in requested:
        row=by_id.get(eid)
        if not row or row.get('validated') is not True:
            raise ValueError('Connaissance indisponible ou non validée')
        item={k:row[k] for k in ('id','version','title','content','source')}
        budget-=sum(len(str(v)) for v in item.values())
        if budget<0: raise ValueError('Contexte trop volumineux')
        result.append(item)
    return result

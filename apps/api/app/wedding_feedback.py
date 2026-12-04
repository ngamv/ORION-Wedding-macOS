"""Human feedback, isolated by owner and dossier; no autonomous learning."""
FEEDBACK_DDL = '''CREATE TABLE IF NOT EXISTS wedding_mission_feedback (
 owner INTEGER NOT NULL, dossier TEXT NOT NULL, mission_key TEXT NOT NULL,
 rating INTEGER CHECK(rating BETWEEN 1 AND 5), correction TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
 PRIMARY KEY(owner,dossier,mission_key))'''
INSERT_FEEDBACK = '''INSERT INTO wedding_mission_feedback(owner,dossier,mission_key,rating,correction)
 SELECT :owner,:dossier,:key,:rating,:correction WHERE EXISTS (
 SELECT 1 FROM wedding_missions WHERE owner=:owner AND dossier=:dossier AND mission_key=:key
 AND state IN ('accepted','rejected'))'''
READ_FEEDBACK = '''SELECT f.mission_key,m.task_id,m.revision,m.state,f.rating,f.correction,f.created_at
 FROM wedding_mission_feedback f JOIN wedding_missions m
 ON m.owner=f.owner AND m.dossier=f.dossier AND m.mission_key=f.mission_key
 WHERE f.owner=:owner AND f.dossier=:dossier ORDER BY f.created_at DESC,f.mission_key LIMIT 100'''

def validate_feedback(accepted, rating, correction):
    if type(accepted) is not bool or (rating is not None and (type(rating) is not int or not 1 <= rating <= 5)):
        raise ValueError('Évaluation invalide')
    if not isinstance(correction,str) or len(correction)>2000:
        raise ValueError('Correction invalide')
    return correction.strip()

# Aggregate the full history, not the 100-row display window.
READ_LEARNING = '''SELECT m.task_id, COUNT(*) AS reviewed,
 SUM(CASE WHEN m.state='rejected' THEN 1 ELSE 0 END) AS rejected,
 COUNT(f.rating) AS rated, AVG(f.rating) AS average_rating,
 SUM(CASE WHEN length(trim(f.correction))>0 THEN 1 ELSE 0 END) AS corrected
 FROM wedding_mission_feedback f JOIN wedding_missions m
 ON m.owner=f.owner AND m.dossier=f.dossier AND m.mission_key=f.mission_key
 WHERE f.owner=:owner AND f.dossier=:dossier
 GROUP BY m.task_id ORDER BY m.task_id'''

def learning_summary(rows):
    """Descriptive signals only; no causal inference or prompt mutation."""
    result=[]
    for row in rows:
        item=dict(row)
        avg=item['average_rating']
        item['review_recommended'] = item['reviewed'] >= 2 and (
            item['rejected'] >= 2 or (item['rated'] >= 2 and avg <= 2.5))
        item['requires_human_review']=True
        result.append(item)
    return result

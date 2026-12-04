import unittest,json
from pathlib import Path
from datetime import date
from app.wedding_tasks import catalogue,plan,pending
class WeddingTasks(unittest.TestCase):
    def test_catalogue(self):
        rows=catalogue(); self.assertEqual([r['id'] for r in rows],list(range(1,101)))
        skills={s['id']:s['agent_id'] for s in json.loads((Path(__file__).parents[1]/'app/wedding_skills.json').read_text())}
        for r in rows:
            self.assertEqual(skills[r['skill_id']],r['agent_id']); self.assertTrue(all(d<r['id'] for d in r['dependencies'])); self.assertFalse(r['external_actions'])
    def test_options(self):
        rows={r['id']:r for r in plan(date(2027,6,1),{})}; self.assertNotIn(52,rows); self.assertEqual(rows[54]['dependencies'],[44,45,46]); self.assertNotIn(8,rows)
        self.assertEqual(len(plan(date(2027,6,1),dict(religieuse=True,laique=True,lune_de_miel=True,contrat_mariage=True))),100)
    def test_dates(self):
        rows={r['id']:r for r in plan(date(2027,6,1),{})}; self.assertEqual(rows[90]['due_date'],'2027-06-01'); self.assertEqual(rows[100]['due_date'],'2027-07-31')
    def test_pending(self):
        rows=plan(date(2027,6,1),{}); p={r['id']:r for r in pending(rows,{1,3,5},date(2027,6,1))}; self.assertFalse(p[6]['blocked']); self.assertTrue(p[6]['overdue']); self.assertNotIn(1,p)
    def test_enrichment(self):
        rows=catalogue()
        self.assertEqual(len({r['phase'] for r in rows}),9)
        self.assertEqual(len({r['category'] for r in rows}),12)
        self.assertTrue(all(r['operational_guidance'] and r['human_validation_required'] for r in rows))
        self.assertTrue(all(rows[i-1]['official_review_required'] for i in (38,44,52,54,99)))

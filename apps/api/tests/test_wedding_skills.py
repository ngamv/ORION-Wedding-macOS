import unittest
from app.wedding_skills import catalog, prepare
from app.agents.wedding_catalog import PROFILES
class SkillTests(unittest.TestCase):
    def setUp(self):
        self.row=catalog()[0]; self.args=[self.row['id'],self.row['agent_id'],{k:'exemple' for k in self.row['required_inputs']},self.row['version'],True]
    def test_catalog(self):
        rows=catalog(); self.assertEqual(len(rows),30); self.assertEqual(len({r['id'] for r in rows}),30)
        self.assertEqual({r['agent_id'] for r in rows},{'wedding_'+p[0] for p in PROFILES})
        self.assertTrue(all(r['status']=='draft' and not r['external_actions'] for r in rows))
    def test_prepare(self): self.assertEqual(prepare(*self.args)['status'],'approved_for_this_task_only')
    def test_reject(self):
        for index,value in [(0,'unknown'),(1,'wedding_budget'),(2,{}),(3,'old'),(4,False),(2,{k:' ' for k in self.row['required_inputs']})]:
            args=self.args.copy(); args[index]=value
            with self.assertRaises(ValueError): prepare(*args)
    def test_filter(self): self.assertTrue(all(r['agent_id']=='wedding_budget' for r in catalog('wedding_budget')))

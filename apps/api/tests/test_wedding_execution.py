import unittest
from datetime import date
from app.wedding_execution import queue,dispatch
from app.wedding_skills import catalog
class WeddingExecution(unittest.TestCase):
    day=date(2027,6,1)
    def test_queue(self):
        rows={r['id']:r for r in queue(self.day,{},[],self.day)}
        self.assertEqual(rows[6]['state'],'blocked'); self.assertEqual(rows[6]['missing_dependencies'],[1,3,5]); self.assertNotIn(100,rows)
    def test_invalid_history(self):
        for done in ([6],[52],[True]):
            with self.assertRaises(ValueError): queue(self.day,{},done,self.day)
    def test_options(self):
        with self.assertRaises(ValueError): queue(self.day,{'typo':True},[],self.day)
    def test_dispatch(self):
        row=next(r for r in queue(self.day,{},[],self.day) if r['id']==1)
        skill=next(s for s in catalog() if s['id']==row['skill_id']); inputs={k:'test' for k in skill['required_inputs']}
        result=dispatch(self.day,{},[],self.day,1,inputs,skill['version'],True)
        self.assertFalse(result['external_actions']); self.assertTrue(result['completion_requires_human'])
        with self.assertRaises(ValueError): dispatch(self.day,{},[],self.day,1,inputs,skill['version'],False)
        with self.assertRaises(ValueError): dispatch(self.day,{},[],self.day,6,inputs,skill['version'],True)

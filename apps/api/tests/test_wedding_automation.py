import unittest
from datetime import date
from app.wedding_dossiers import snapshot
from app.wedding_automation import candidates

class WeddingAutomation(unittest.TestCase):
    day = date(2027,6,1)
    def test_stable_keys(self):
        data = snapshot(self.day, {}, [])
        a = candidates('a',1,data,self.day)
        b = candidates('a',2,data,self.day)
        self.assertEqual([r['key'] for r in a],[r['key'] for r in b])
        self.assertEqual(len(a),len({r['key'] for r in a}))
        self.assertTrue(all(r['delivery_state']=='not_sent' for r in a))
    def test_dependencies_and_completion(self):
        data = snapshot(self.day, {}, [1,3,5])
        rows = {r['task_id']:r for r in candidates('a',1,data,self.day)}
        self.assertNotIn(1,rows)
        self.assertEqual(rows[6]['kind'],'overdue')
        self.assertNotIn(52,rows)
    def test_blocked(self):
        rows = {r['task_id']:r for r in candidates('a',1,snapshot(self.day,{},[]),self.day)}
        self.assertEqual(rows[6]['kind'],'blocked')
        self.assertEqual(rows[6]['missing_dependencies'],[1,3,5])
    def test_invalid_horizon(self):
        with self.assertRaises(ValueError): candidates('a',1,snapshot(self.day,{},[]),self.day,366)

import unittest
from app.agents.evaluator import evaluate_tasks

class EvaluatorTests(unittest.TestCase):
    def row(self, rating=2, correction='Total incorrect', status='completed'):
        return {'agent_id':'router','status':status,'output':{'routed_to':'budget','feedback_history':[{'rating':5,'approved':True},{'rating':rating,'approved':False,'correction':correction}]}}
    def test_latest_only(self):
        r=evaluate_tasks([self.row()])[0]
        self.assertEqual((r['agent_id'],r['reviewed_tasks'],r['mean_human_rating']),('budget',1,2))
    def test_recurring(self):
        r=evaluate_tasks([self.row(),self.row(correction=' TOTAL  incorrect '),self.row()])[0]
        self.assertEqual(r['recurring_corrections'][0]['tasks'],3)
        self.assertTrue(r['proposals'])
    def test_failed(self):
        r=evaluate_tasks([self.row(status='failed')])[0]
        self.assertEqual(r['technical_success_rate'],0)
        self.assertIsNone(r['mean_human_rating'])
    def test_no_feedback(self):
        r=evaluate_tasks([{'agent_id':'a','status':'completed','output':None}])[0]
        self.assertIsNone(r['mean_human_rating'])
        self.assertEqual(r['technical_success_rate'],1)
    def test_empty(self):
        self.assertEqual(evaluate_tasks([]),[])

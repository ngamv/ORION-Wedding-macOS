import unittest
from app.agents.prompt_optimizer import propose_prompt
from app.agents.prompt_comparison import compare

class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.p = propose_prompt('agent', 'original', {'quality_review_requested': True})
        self.rows = [dict(case_id=str(i), baseline_rating=3, candidate_rating=4) for i in range(5)]
    def test_positive(self):
        r = compare(self.p, 'original', self.rows)
        self.assertTrue(r['eligible_for_human_review']); self.assertFalse(r['activated']); self.assertFalse(r['behavioral_tested'])
    def test_regression(self):
        self.rows[0]['candidate_rating']=2
        self.assertFalse(compare(self.p,'original',self.rows)['eligible_for_human_review'])
    def test_insufficient(self):
        self.assertFalse(compare(self.p,'original',self.rows[:4])['eligible_for_human_review'])
    def test_invalid(self):
        for rows in (self.rows+[self.rows[0]], [dict(case_id='x',baseline_rating=True,candidate_rating=4)]):
            with self.assertRaises(ValueError): compare(self.p,'original',rows)
        with self.assertRaises(ValueError): compare(self.p,'changed',self.rows)

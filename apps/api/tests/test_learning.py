import unittest
from app.agents.learning import require_quality, record_feedback

class LearningTests(unittest.TestCase):
    def test_gate(self):
        for value in ('', 'OUTIL: calculate {}', None):
            with self.assertRaises(ValueError):
                require_quality({'result': value})
    def test_valid(self):
        self.assertFalse(require_quality({'result':'Proposition'})['quality']['human_validated'])
    def test_history(self):
        original = {'result':'Proposition'}
        first = record_feedback(original, 3, 'Corriger le total', False)
        second = record_feedback(first, 4, 'Relu', True)
        self.assertEqual(len(second['feedback_history']), 2)
        self.assertEqual(len(first['feedback_history']), 1)
        self.assertNotIn('feedback_history', original)
        self.assertTrue(second['quality']['human_validated'])
    def test_invalid_approval(self):
        with self.assertRaises(ValueError):
            record_feedback({'result':''}, 5, '', True)
    def test_invalid_rating(self):
        with self.assertRaises(ValueError):
            record_feedback({'result':'OK'}, 6, '', False)
    def test_length(self):
        with self.assertRaises(ValueError):
            record_feedback({'result':'OK'}, 3, 'x'*4001, False)

import unittest
from app.agents.quality import assess_output

class QualityTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(assess_output('  ')['status'], 'review_required')
    def test_tool(self):
        self.assertEqual(assess_output('OUTIL: calculate {}')['status'], 'review_required')
    def test_valid(self):
        self.assertEqual(assess_output('Proposition à vérifier')['status'], 'format_passed')
        self.assertFalse(assess_output('Proposition')['human_validated'])

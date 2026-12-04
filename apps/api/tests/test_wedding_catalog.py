import unittest
from app.agents.wedding_catalog import PROFILES, WORKFLOWS
from app.agents.workflow_optimizer import validate_steps

class WeddingCatalogTests(unittest.TestCase):
    def test_profiles(self):
        self.assertEqual(len(PROFILES),20)
        self.assertEqual(len({p[0] for p in PROFILES}),20)
    def test_workflows(self):
        ids={'wedding_'+p[0] for p in PROFILES}
        self.assertEqual(len(WORKFLOWS),20)
        for w in WORKFLOWS: validate_steps(w['steps'],ids.__contains__)
    def test_deliverables(self):
        self.assertTrue(all(len(p)==4 and all(p) for p in PROFILES))

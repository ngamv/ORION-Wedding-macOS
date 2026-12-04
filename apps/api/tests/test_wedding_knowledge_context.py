import unittest
from app.wedding_knowledge_context import select_drafts
import test_wedding_run as fixtures
from app.wedding_run import execute_prepared

class DraftContext(unittest.IsolatedAsyncioTestCase):
    def test_scope_and_bounds(self):
        from app.wedding_knowledge import catalog
        rows = select_drafts('wedding_budget','budget','coûts et marge')
        self.assertTrue(rows)
        self.assertLessEqual(len(rows),3)
        self.assertTrue(all(not r['verified'] and r['status']=='draft' and len(r['content'])<=1000 for r in rows))
        self.assertLessEqual({r['id'] for r in rows},{r['id'] for r in catalog(agent_id='wedding_budget')})
    def test_unknown(self):
        self.assertEqual(select_drafts('unknown','budget','coûts'),[])
    def test_deterministic(self):
        self.assertEqual(select_drafts('wedding_budget','budget','coûts'),select_drafts('wedding_budget','budget','coûts'))
    async def test_execution_provenance(self):
        agent=fixtures.Agent()
        mission=fixtures.WeddingRun().mission()
        result=await execute_prepared(mission,{'wedding_budget':agent})
        self.assertEqual([r['id'] for r in agent.context['knowledge_drafts']],[r['id'] for r in result['knowledge_drafts_used']])
        self.assertTrue(agent.context['knowledge_drafts'])
        self.assertFalse(result['completed'])

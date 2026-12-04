import unittest
from app.wedding_improvement import improvement_proposals
from app.agents.prompt_optimizer import digest

class Agent:
    category='wedding'
    tool_slugs=()
    def _system_prompt(self): return 'Original'

class ImprovementTests(unittest.TestCase):
    def setUp(self):
        self.row=dict(task_id=1,reviewed=2,rejected=2,rated=0,average_rating=None,corrected=0)
        self.tasks=[dict(id=1,agent_id='wedding_budget')]
        self.agent=Agent()
        self.registry={'wedding_budget':self.agent}
    def propose(self): return improvement_proposals([self.row],self.tasks,self.registry)
    def test_draft_only(self):
        p=self.propose()[0]
        self.assertEqual(p['baseline_sha256'],digest('Original'))
        self.assertEqual(p['candidate_sha256'],digest(p['candidate_prompt']))
        self.assertFalse(p['activated']); self.assertFalse(p['cause_established'])
        self.assertTrue(p['human_validation_required'])
        self.assertEqual(self.agent._system_prompt(),'Original')
        self.assertEqual(p,self.propose()[0])
    def test_insufficient_evidence(self):
        self.row.update(reviewed=1,rejected=1)
        self.assertEqual(self.propose(),[])
    def test_unauthorized_agent(self):
        self.agent.tool_slugs=('send',)
        self.assertEqual(self.propose(),[])
    def test_unknown_task(self):
        self.row['task_id']=99
        self.assertEqual(self.propose(),[])

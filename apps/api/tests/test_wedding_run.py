import unittest
from app.wedding_run import execute_prepared

class Agent:
    category='wedding'
    tool_slugs=()
    async def run(self, task, context):
        self.context=context
        return {'result': 'Proposition de budget'}

class WeddingRun(unittest.IsolatedAsyncioTestCase):
    def mission(self):
        return dict(agent_id='wedding_budget',task_id=1,task='Budget',skill={'id':'budget'},guidance='Réserve',due_date='2027-01-01',official_review_required=False)
    async def test_result(self):
        agent=Agent(); result=await execute_prepared(self.mission(),{'wedding_budget':agent})
        self.assertFalse(result['completed']); self.assertEqual(result['state'],'awaiting_human_review'); self.assertEqual(agent.context['wedding_skill'],{'id':'budget'})
    async def test_unknown(self):
        with self.assertRaises(ValueError): await execute_prepared(self.mission(),{})
    async def test_tools(self):
        agent=Agent(); agent.tool_slugs=('send_email',)
        with self.assertRaises(ValueError): await execute_prepared(self.mission(),{'wedding_budget':agent})
    async def test_empty(self):
        class Empty(Agent):
            async def run(self,*args): return {'result':' '}
        with self.assertRaises(ValueError): await execute_prepared(self.mission(),{'wedding_budget':Empty()})

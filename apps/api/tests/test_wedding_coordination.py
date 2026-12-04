import unittest
from app.wedding_coordination import coordinate
import test_wedding_run as fixtures
Agent = fixtures.Agent

class Coordination(unittest.IsolatedAsyncioTestCase):
    async def test_sequence(self):
        m=fixtures.WeddingRun().mission(); n={**m,'task_id':2}; events=[]
        async def save(i,s,r): events.append((i,s))
        r=await coordinate([m,n],{'wedding_budget':Agent()},approved=True,checkpoint=save)
        self.assertEqual(events,[(1,'running'),(1,'awaiting_human_review'),(2,'running'),(2,'awaiting_human_review')]); self.assertFalse(r['completed'])
    async def test_duplicate(self):
        m=fixtures.WeddingRun().mission()
        with self.assertRaises(ValueError): await coordinate([m,m],{},approved=True,checkpoint=None)
    async def test_stop(self):
        class Bad(Agent):
            async def run(self,*a): raise RuntimeError()
        m=fixtures.WeddingRun().mission(); events=[]
        async def save(i,s,r): events.append((i,s))
        r=await coordinate([m,{**m,'task_id':2}],{'wedding_budget':Bad()},approved=True,checkpoint=save)
        self.assertEqual(events,[(1,'running'),(1,'uncertain')]); self.assertEqual(r['state'],'manual_review')
    async def test_checkpoint_failure(self):
        class Never(Agent):
            async def run(self,*a): raise AssertionError('must not run')
        async def save(*a): raise OSError()
        with self.assertRaises(OSError): await coordinate([fixtures.WeddingRun().mission()],{'wedding_budget':Never()},approved=True,checkpoint=save)
    async def test_context_is_bounded_and_unvalidated(self):
        class Recording(Agent):
            def __init__(self): self.contexts=[]
            async def run(self, task, context):
                self.contexts.append(context)
                return {'result':'x'*2100}
        agent=Recording(); m=fixtures.WeddingRun().mission()
        async def save(*args): pass
        await coordinate([{**m,'task_id':i} for i in range(1,6)],{'wedding_budget':agent},approved=True,checkpoint=save)
        self.assertEqual(agent.contexts[0]['previous_unvalidated_drafts'],[])
        drafts=agent.contexts[-1]['previous_unvalidated_drafts']
        self.assertEqual([d['task_id'] for d in drafts],[2,3,4])
        self.assertTrue(all(not d['human_validated'] and d['truncated'] and len(d['result'])==2000 for d in drafts))
        await coordinate([m],{'wedding_budget':agent},approved=True,checkpoint=save)
        self.assertEqual(agent.contexts[-1]['previous_unvalidated_drafts'],[])

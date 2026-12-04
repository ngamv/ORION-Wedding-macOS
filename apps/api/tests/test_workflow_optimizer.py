import unittest
import asyncio
from app.agents.workflow_optimizer import execute_steps, validate_steps, analyze_workflow

class WorkflowTests(unittest.IsolatedAsyncioTestCase):
    async def test_context_reset(self):
        calls=[]; saved=[]
        async def invoke(a,t):
            calls.append(t); return 'result '+a
        async def save(r,s): saved.append((r,s))
        await execute_steps([{'agent_id':'a'},{'agent_id':'b','pass_output':False},{'agent_id':'c'}], 'task', invoke, save)
        self.assertIn('result a',calls[1]); self.assertEqual(calls[2],'task')
        self.assertEqual([s for _,s in saved],['running','running','completed'])
        self.assertEqual(len(saved[0][0]),1)
    async def test_failure_stops(self):
        calls=[]; saved=[]
        async def invoke(a,t): calls.append(a); return ''
        async def save(r,s): saved.append(s)
        await execute_steps([{'agent_id':'a'},{'agent_id':'b'}],'task',invoke,save)
        self.assertEqual(calls,['a']); self.assertEqual(saved,['failed'])
    async def test_timeout(self):
        async def invoke(a,t): await asyncio.sleep(1)
        async def save(r,s): self.assertEqual(s,'failed')
        r=await execute_steps([{'agent_id':'a'}],'task',invoke,save,timeout=.001)
        self.assertEqual(r[0]['error'],'TimeoutError')
    async def test_secret_error_not_exposed(self):
        async def invoke(a,t): raise RuntimeError('secret')
        async def save(r,s): pass
        r=await execute_steps([{'agent_id':'a'}],'task',invoke,save)
        self.assertNotIn('secret',str(r))
    def test_invalid_steps(self):
        for steps in [[],[{'agent_id':'unknown'}],[{'agent_id':'a','pass_output':'false'}],[{'agent_id':'a'}]*31]:
            with self.assertRaises(ValueError): validate_steps(steps,lambda a:a=='a')
    def test_diagnostics(self):
        steps=[{'agent_id':'a','pass_output':False},{'agent_id':'a'}]
        report=analyze_workflow(steps,[{'steps_results':[{'step':0,'agent_id':'a','error':'ValueError'}]},{'steps_results':[{'step':0,'agent_id':'b','error':'ValueError'}]}])
        self.assertEqual(report['comparable_runs'],1)
        self.assertEqual(len(report['suggestions']),2)
        self.assertFalse(report['activated'])

    async def test_resume_prefix(self):
        calls=[]
        async def invoke(a,t): calls.append((a,t)); return 'valid output'
        async def save(r,s): pass
        steps=[{'agent_id':'a'},{'agent_id':'b'}]
        saved=await execute_steps(steps[:1],'task',invoke,save)
        calls.clear()
        result=await execute_steps(steps,'task',invoke,save,saved=saved)
        self.assertEqual([a for a,t in calls],['b'])
        self.assertIn('valid output',calls[0][1]); self.assertEqual(len(result),2)
    async def test_resume_complete_no_calls(self):
        async def invoke(a,t): self.fail('unexpected invocation')
        async def save(r,s): self.fail('unexpected checkpoint')
        saved=[dict(step=0,agent_id='a',label='a',result='valid output',error=None)]
        self.assertEqual(await execute_steps([{'agent_id':'a'}],'task',invoke,save,saved=saved),saved)
    async def test_resume_reject_failed_or_mismatched(self):
        async def invoke(a,t): self.fail('unexpected invocation')
        async def save(r,s): self.fail('unexpected checkpoint')
        for row in [dict(step=0,agent_id='a',label='a',result='valid output',error='TimeoutError'),dict(step=0,agent_id='b',label='b',result='valid output',error=None)]:
            with self.assertRaises(ValueError):
                await execute_steps([{'agent_id':'a'}],'task',invoke,save,saved=[row])

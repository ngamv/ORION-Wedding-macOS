import unittest
from app.agents.adaptive import validate_plan, fingerprint, execute, propose

P=[{'id':'a','agent_id':'x','task':'first','depends_on':[]},{'id':'b','agent_id':'x','task':'second','depends_on':['a']}]
class AdaptiveTests(unittest.IsolatedAsyncioTestCase):
    def test_invalid(self):
        for p in [[],[dict(P[0],depends_on=['a'])],[dict(P[0],agent_id='skill:send_email')],[P[0],P[0]]]:
            with self.assertRaises(ValueError): validate_plan(p,{'x'})
    async def test_approval(self):
        async def never(*args): self.fail('unexpected execution')
        with self.assertRaises(ValueError): await execute(P,{'x'},'wrong',never,never)
    async def test_dependency(self):
        calls=[]; states=[]
        async def invoke(a,t): calls.append(t); return 'valid output'
        async def save(r,s): states.append(s)
        await execute(P,{'x'},fingerprint(P),invoke,save)
        self.assertIn('valid output',calls[1]); self.assertEqual(states,['running','completed'])
    async def test_failure(self):
        async def invoke(a,t): return ''
        async def save(r,s): self.assertEqual(s,'failed')
        r=await execute(P,{'x'},fingerprint(P),invoke,save)
        self.assertEqual(list(r),['a'])
    async def test_preview(self):
        import json
        async def chat(*args,**kwargs): return json.dumps(P)
        r=await propose('mission',{'x':'agent'},chat)
        self.assertTrue(r['human_validation_required'])
        self.assertEqual(r['fingerprint'],fingerprint(P))

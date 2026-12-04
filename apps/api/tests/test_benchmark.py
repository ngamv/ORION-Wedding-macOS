import unittest
from app.agents.adaptive import execute, fingerprint, validate_plan
from app.agents.quality import assess_output

class BenchmarkTests(unittest.IsolatedAsyncioTestCase):
    def test_quality_matrix(self):
        for value, expected in [(None,False),('',False),('  ',False),('OUTIL: x',False),('Réponse',True)]:
            with self.subTest(value=value):
                self.assertEqual(not assess_output(value)['issues'],expected)
    def test_plan_limits(self):
        for n in (1,8,9):
            p=[dict(id=str(i),agent_id='a',task='test',depends_on=[]) for i in range(n)]
            if n==9:
                with self.assertRaises(ValueError): validate_plan(p,{'a'})
            else: self.assertEqual(validate_plan(p,{'a'}),p)
    async def test_independent_context(self):
        p=[dict(id=str(i),agent_id='a',task='test',depends_on=[]) for i in range(2)]
        calls=[]
        async def invoke(a,t): calls.append(t); return 'unique-result'
        async def save(r,s): pass
        await execute(p,{'a'},fingerprint(p),invoke,save)
        self.assertNotIn('unique-result',calls[1])
    async def test_tamper(self):
        p=[dict(id='a',agent_id='a',task='test',depends_on=[])]
        h=fingerprint(p); p[0]['task']='changed'
        async def never(*args): self.fail('unexpected execution')
        with self.assertRaises(ValueError): await execute(p,{'a'},h,never,never)

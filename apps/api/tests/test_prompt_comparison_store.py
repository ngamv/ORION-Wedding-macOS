import asyncio
import unittest
from sqlalchemy import create_engine,text
from app.agents.prompt_optimizer import propose_prompt
from app.agents.prompt_comparison_store import record,read

class Adapter:
    def __init__(self,c): self.c=c
    async def execute(self,s,p=None): return self.c.execute(s,p or {})

class StoreTests(unittest.TestCase):
    def setUp(self):
        self.engine=create_engine('sqlite://')
        self.p=propose_prompt('agent','original',{'quality_review_requested':True})
        self.rows=[dict(case_id=str(i),baseline_rating=3,candidate_rating=4) for i in range(5)]
    def tearDown(self): self.engine.dispose()
    def test_dedup_and_isolation(self):
        with self.engine.begin() as c:
            db=Adapter(c)
            k=asyncio.run(record(db,1,'a',self.p,'original',self.rows))
            self.assertEqual(k,asyncio.run(record(db,1,'a',self.p,'original',self.rows[::-1])))
            self.assertEqual(c.execute(text('SELECT COUNT(*) FROM prompt_comparisons')).scalar(),1)
            self.assertIsNone(asyncio.run(read(db,2,'a',k)))
            self.assertIsNone(asyncio.run(read(db,1,'b',k)))
        with self.engine.begin() as c:
            result=asyncio.run(read(Adapter(c),1,'a',k))['result']
            self.assertFalse(result['activated']); self.assertFalse(result['behavioral_tested'])
    def test_invalid(self):
        with self.engine.begin() as c:
            with self.assertRaises(ValueError): asyncio.run(record(Adapter(c),1,'a',self.p,'wrong',self.rows))
    def test_rollback(self):
        with self.engine.connect() as c:
            k=asyncio.run(record(Adapter(c),1,'a',self.p,'original',self.rows)); c.rollback()
            self.assertIsNone(asyncio.run(read(Adapter(c),1,'a',k)))

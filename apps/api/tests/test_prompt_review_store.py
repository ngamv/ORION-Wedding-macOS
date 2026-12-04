import asyncio
import unittest
from sqlalchemy import create_engine
from app.agents.prompt_optimizer import propose_prompt
from app.agents.prompt_comparison_store import record
from app.agents.prompt_review_store import review,get_review
from test_prompt_comparison_store import Adapter

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.engine=create_engine('sqlite://')
        self.p=propose_prompt('agent','original',{'quality_review_requested':True})
    def tearDown(self): self.engine.dispose()
    def evidence(self,db,n=5):
        return asyncio.run(record(db,1,'a',self.p,'original',[dict(case_id=str(i),baseline_rating=3,candidate_rating=4) for i in range(n)]))
    def test_immutable_and_idempotent(self):
        with self.engine.begin() as c:
            db=Adapter(c); k=self.evidence(db)
            a=asyncio.run(review(db,1,'a',k,'accept_for_testing','ok'))
            self.assertFalse(a['activation_authorized'])
            self.assertEqual(a,asyncio.run(review(db,1,'a',k,'accept_for_testing','ok')))
            with self.assertRaises(ValueError): asyncio.run(review(db,1,'a',k,'reject','non'))
    def test_scope_and_eligibility(self):
        with self.engine.begin() as c:
            db=Adapter(c); k=self.evidence(db,1)
            for owner,dossier in [(2,'a'),(1,'b'),(1,'a')]:
                with self.assertRaises(ValueError): asyncio.run(review(db,owner,dossier,k,'accept_for_testing','ok'))
            asyncio.run(review(db,1,'a',k,'reject','insuffisant'))
            self.assertIsNone(asyncio.run(get_review(db,2,'a',k)))
    def test_rollback(self):
        with self.engine.begin() as c: k=self.evidence(Adapter(c))
        with self.engine.connect() as c:
            db=Adapter(c); asyncio.run(review(db,1,'a',k,'reject','non')); c.rollback()
            self.assertIsNone(asyncio.run(get_review(db,1,'a',k)))

import unittest, tempfile
from sqlalchemy import create_engine, text
from app.wedding_sequence_store import run_sequence, CheckpointConflict
from app.wedding_mission_store import READ
import test_wedding_run as fixtures
Agent = fixtures.Agent

class SequenceStore(unittest.IsolatedAsyncioTestCase):
    async def test_persistence_and_no_replay(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine=create_engine('sqlite:///'+tmp+'/db.sqlite')
            try:
                with engine.connect() as conn:
                    conn.execute(text('CREATE TABLE wedding_dossiers(id TEXT,user_id INTEGER,revision INTEGER)'))
                    conn.execute(text("INSERT INTO wedding_dossiers VALUES ('d',1,1)")); conn.commit()
                    class DB:
                        async def execute(self,s,p=None): return conn.execute(s,p or {})
                        async def commit(self): conn.commit()
                        async def rollback(self): conn.rollback()
                    m=fixtures.WeddingRun().mission(); missions=[m,{**m,'task_id':2}]
                    result=await run_sequence(DB(),1,'d',1,missions,{'wedding_budget':Agent()},approved=True)
                    self.assertEqual(len(result['results']),2)
                    with self.assertRaises(CheckpointConflict):
                        await run_sequence(DB(),1,'d',1,missions,{'wedding_budget':Agent()},approved=True)
                    rows=conn.execute(text(READ),dict(owner=1,dossier='d')).all()
                    self.assertEqual(len(rows),2); self.assertTrue(all(r[3]=='awaiting_human_review' for r in rows))
                    with self.assertRaises(CheckpointConflict):
                        await run_sequence(DB(),1,'d',2,missions,{'wedding_budget':Agent()},approved=True)
            finally: engine.dispose()

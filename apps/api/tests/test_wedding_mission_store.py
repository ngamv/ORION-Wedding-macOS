import sqlite3, unittest, tempfile
from pathlib import Path
from app.wedding_mission_store import DDL, RESERVE, FINISH, REVIEW, READ, identity

class MissionStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'test.db'; self.db=sqlite3.connect(self.path); self.addCleanup(self.db.close)
        self.db.execute('CREATE TABLE wedding_dossiers(id TEXT,user_id INTEGER,revision INTEGER)')
        self.db.execute("INSERT INTO wedding_dossiers VALUES ('d',1,1)"); self.db.execute(DDL); self.db.commit()
        self.p=dict(owner=1,dossier='d',key='k',revision=1,task_id=1,context='{}')
    def reserve(self,**kw): return self.db.execute(RESERVE,{**self.p,**kw}).rowcount
    def test_duplicate_and_reopen(self):
        self.assertEqual(self.reserve(),1); self.db.commit()
        with sqlite3.connect(self.path) as other:
            self.assertEqual(other.execute(RESERVE,self.p).rowcount,0)
            self.assertEqual(other.execute(READ,self.p).fetchone()[3],'running')
    def test_owner_revision(self):
        self.assertEqual(self.reserve(owner=2),0); self.assertEqual(self.reserve(revision=2),0)
    def test_review_once(self):
        self.reserve(); self.assertEqual(self.db.execute(REVIEW,dict(self.p,state='accepted')).rowcount,0)
        self.assertEqual(self.db.execute(FINISH,dict(self.p,state='awaiting_human_review',result='{}')).rowcount,1)
        self.assertEqual(self.db.execute(REVIEW,dict(self.p,state='accepted')).rowcount,1)
        self.assertEqual(self.db.execute(REVIEW,dict(self.p,state='rejected')).rowcount,0)
    def test_stale_review_and_isolation(self):
        self.reserve(); self.db.execute(FINISH,dict(self.p,state='awaiting_human_review',result='{}'))
        self.db.execute('UPDATE wedding_dossiers SET revision=2')
        self.assertEqual(self.db.execute(REVIEW,dict(self.p,state='accepted')).rowcount,0)
        self.assertEqual(self.db.execute(READ,dict(self.p,owner=2)).fetchall(),[])
    def test_identity(self):
        self.assertEqual(identity(1,{'a':1,'b':2}),identity(1,{'b':2,'a':1}))
        self.assertNotEqual(identity(1,{'a':1})[0],identity(2,{'a':1})[0])

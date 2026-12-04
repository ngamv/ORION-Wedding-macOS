import sqlite3, unittest
from app.wedding_mission_store import DDL, RESERVE, FINISH, REVIEW
from app.wedding_feedback import FEEDBACK_DDL, INSERT_FEEDBACK, READ_FEEDBACK, validate_feedback

class FeedbackTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.addCleanup(self.db.close)
        self.db.execute('CREATE TABLE wedding_dossiers(id TEXT,user_id INTEGER,revision INTEGER)')
        self.db.execute("INSERT INTO wedding_dossiers VALUES ('d',1,1)")
        self.db.execute(DDL); self.db.execute(FEEDBACK_DDL)
        self.p=dict(owner=1,dossier='d',key='k',revision=1,task_id=1,context='{}',rating=2,correction='Revoir budget')
        self.db.execute(RESERVE,self.p); self.db.execute(FINISH,dict(self.p,state='awaiting_human_review',result='{}')); self.db.commit()
    def test_requires_review(self):
        self.assertEqual(self.db.execute(INSERT_FEEDBACK,self.p).rowcount,0)
    def test_review_and_isolation(self):
        self.db.execute(REVIEW,dict(self.p,state='rejected'))
        self.assertEqual(self.db.execute(INSERT_FEEDBACK,self.p).rowcount,1)
        self.assertEqual(self.db.execute(READ_FEEDBACK,self.p).fetchone()[5],'Revoir budget')
        self.assertEqual(self.db.execute(READ_FEEDBACK,dict(self.p,owner=2)).fetchall(),[])
        with self.assertRaises(sqlite3.IntegrityError): self.db.execute(INSERT_FEEDBACK,self.p)
    def test_rollback(self):
        self.db.execute(REVIEW,dict(self.p,state='accepted')); self.db.execute(INSERT_FEEDBACK,self.p); self.db.rollback()
        self.assertEqual(self.db.execute(READ_FEEDBACK,self.p).fetchall(),[])
        self.assertEqual(self.db.execute(REVIEW,dict(self.p,state='accepted')).rowcount,1)
    def test_validation(self):
        self.assertEqual(validate_feedback(True,None,'  '),'')
        for rating in (True,0,6,'3'):
            with self.assertRaises(ValueError): validate_feedback(True,rating,'')
        with self.assertRaises(ValueError): validate_feedback(False,2,'x'*2001)

    def test_learning_isolation_and_threshold(self):
        from app.wedding_feedback import READ_LEARNING, learning_summary
        self.db.row_factory=sqlite3.Row
        self.db.execute(REVIEW,dict(self.p,state='rejected'))
        self.db.execute(INSERT_FEEDBACK,self.p)
        def summary(owner=1,dossier='d'):
            return learning_summary(self.db.execute(READ_LEARNING,dict(owner=owner,dossier=dossier)))
        self.assertFalse(summary()[0]['review_recommended'])
        self.assertEqual(summary(2),[])
        self.assertEqual(summary(dossier='other'),[])
        p=dict(self.p,key='k2')
        self.db.execute(RESERVE,p)
        self.db.execute(FINISH,dict(p,state='awaiting_human_review',result='{}'))
        self.db.execute(REVIEW,dict(p,state='rejected'))
        self.db.execute(INSERT_FEEDBACK,dict(p,rating=None))
        row=summary()[0]
        self.assertEqual((row['reviewed'],row['rated'],row['rejected'],row['average_rating']),(2,1,2,2.0))
        self.assertTrue(row['review_recommended'])

    def test_learning_missing_ratings(self):
        from app.wedding_feedback import learning_summary
        row=dict(task_id=1,reviewed=3,rejected=0,rated=0,average_rating=None,corrected=0)
        self.assertFalse(learning_summary([row])[0]['review_recommended'])
        row.update(rated=2,average_rating=2.5)
        self.assertTrue(learning_summary([row])[0]['review_recommended'])

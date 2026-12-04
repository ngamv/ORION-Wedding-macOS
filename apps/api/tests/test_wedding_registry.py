import unittest, tempfile, asyncio
from datetime import date
from pathlib import Path
from sqlalchemy import create_engine, text
from app.wedding_reminder_registry import reconcile, DDL
from app.wedding_dossiers import snapshot

class Adapter:
    # Execute production SQL on SQLite; not an async-driver integration test.
    def __init__(self, conn): self.conn = conn
    async def execute(self, stmt, params=None): return self.conn.execute(stmt, params or {})

class Registry(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.engine = create_engine('sqlite:///'+str(Path(self.tmp.name)/'test.db'))
        self.day = date(2027,6,1)
    def tearDown(self):
        self.engine.dispose(); self.tmp.cleanup()
    def scan(self, conn, owner=1, revision=1, completed=()):
        return asyncio.run(reconcile(Adapter(conn),owner,'a',revision,snapshot(self.day,{},list(completed)),self.day))
    def test_repeat_and_restart(self):
        with self.engine.begin() as c: n=self.scan(c)
        self.engine.dispose()
        with self.engine.begin() as c:
            self.assertEqual(self.scan(c),n)
            self.assertEqual(c.execute(text('SELECT COUNT(*) FROM wedding_reminder_registry')).scalar(),n)
    def test_owner_isolation(self):
        with self.engine.begin() as c:
            n=self.scan(c,2); self.scan(c); self.scan(c,1,2,[1])
            self.assertEqual(c.execute(text("SELECT COUNT(*) FROM wedding_reminder_registry WHERE owner=2 AND state='pending' AND revision=1")).scalar(),n)
    def test_stale_revision(self):
        with self.engine.begin() as c: self.scan(c,revision=2,completed=[1])
        with self.assertRaises(ValueError):
            with self.engine.begin() as c: self.scan(c)
        with self.engine.connect() as c:
            self.assertEqual(c.execute(text('SELECT MIN(revision) FROM wedding_reminder_registry')).scalar(),2)
    def test_rollback_and_retry(self):
        with self.engine.begin() as c: n=self.scan(c)
        with self.assertRaises(RuntimeError):
            with self.engine.begin() as c:
                self.scan(c,revision=2,completed=[1]); raise RuntimeError('interruption')
        with self.engine.begin() as c:
            self.assertEqual(c.execute(text("SELECT COUNT(*) FROM wedding_reminder_registry WHERE revision=1 AND state='pending'")).scalar(),n)
            self.scan(c,revision=2,completed=[1])
            self.assertEqual(c.execute(text("SELECT COUNT(*) FROM wedding_reminder_registry WHERE state='pending' AND revision=1")).scalar(),0)

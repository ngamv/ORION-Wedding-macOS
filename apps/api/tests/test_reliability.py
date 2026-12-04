import unittest, tempfile, sqlite3, os, time
from pathlib import Path
from contextlib import closing
from app.reliability import snapshot, prune

class ReliabilityTests(unittest.TestCase):
    def test_wal_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source.db'
            with closing(sqlite3.connect(p)) as c:
                c.execute('PRAGMA journal_mode=WAL')
                c.execute('CREATE TABLE t(x)'); c.execute('INSERT INTO t VALUES (42)'); c.commit()
                dest=snapshot(p,Path(d)/'backups')
                with closing(sqlite3.connect(dest)) as copy:
                    self.assertEqual(copy.execute('SELECT x FROM t').fetchall(),[(42,)])
    def test_missing_source(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError): snapshot(Path(d)/'missing',d)
    def test_prune_only_backups(self):
        with tempfile.TemporaryDirectory() as d:
            for name in ['orion_20200101_000000.db','notes.txt','other.db']:
                p=Path(d)/name; p.touch(); os.utime(p,(1,1))
            self.assertEqual(prune(d,time.time()-60),1)
            self.assertEqual(sorted(p.name for p in Path(d).iterdir()),['notes.txt','other.db'])
    def test_invalid_source_no_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.db'; p.write_bytes(b'not sqlite'*100)
            out=Path(d)/'backups'
            with self.assertRaises(sqlite3.DatabaseError): snapshot(p,out)
            self.assertEqual(list(out.iterdir()),[])

    def test_new_backup_names_and_filter(self):
        from app.reliability import backup_file, list_snapshots
        with tempfile.TemporaryDirectory() as d:
            name='orion_20261201_200000_123456.db'
            (Path(d)/name).touch(); (Path(d)/'other.db').touch()
            self.assertEqual(list_snapshots(d), [name])
            self.assertEqual(backup_file(d,name), Path(d)/name)
            with self.assertRaises(ValueError): backup_file(d,'../other.db')

    def test_restore_new_file(self):
        from app.reliability import restore_to_new_file
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'source.db'
            with closing(sqlite3.connect(p)) as c:
                c.execute('CREATE TABLE t(x)'); c.execute('INSERT INTO t VALUES (42)'); c.commit()
            b=snapshot(p,Path(d)/'backups'); dest=Path(d)/'recovered.db'
            restore_to_new_file(b.parent,b.name,dest)
            with closing(sqlite3.connect(dest)) as c:
                self.assertEqual(c.execute('SELECT x FROM t').fetchall(),[(42,)])
            with self.assertRaises(FileExistsError): restore_to_new_file(b.parent,b.name,dest)

    def test_restore_corrupt_cleanup(self):
        from app.reliability import restore_to_new_file
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'orion_20261201_200000.db'; p.write_bytes(b'bad'*100)
            dest=Path(d)/'recovered.db'
            with self.assertRaises(sqlite3.DatabaseError): restore_to_new_file(d,p.name,dest)
            self.assertFalse(dest.exists())

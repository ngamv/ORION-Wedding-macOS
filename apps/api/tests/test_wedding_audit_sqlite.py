"""SQLite transaction semantics and static route checks; not ORM integration."""
import ast
import unittest
import sqlite3
from pathlib import Path

class AuditSQLiteTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.db.executescript('CREATE TABLE dossier(id TEXT PRIMARY KEY, owner INTEGER, revision INTEGER); CREATE TABLE audit(id TEXT, owner INTEGER, revision INTEGER, action TEXT CHECK(action IN (\'create\',\'update\'))); INSERT INTO dossier VALUES (\'a\',1,1); INSERT INTO audit VALUES (\'a\',1,1,\'create\');')
    def tearDown(self): self.db.close()
    def change(self, owner, revision, action='update'):
        with self.db:
            result=self.db.execute('UPDATE dossier SET revision=? WHERE id=? AND owner=? AND revision=?',(revision+1,'a',owner,revision))
            if result.rowcount != 1: return False
            self.db.execute('INSERT INTO audit VALUES (?,?,?,?)',('a',owner,revision+1,action))
        return True
    def test_owner_and_stale_revision(self):
        self.assertFalse(self.change(2,1)); self.assertTrue(self.change(1,1)); self.assertFalse(self.change(1,1))
        self.assertEqual(self.db.execute('SELECT revision FROM audit ORDER BY revision').fetchall(),[(1,),(2,)])
    def test_atomic_rollback(self):
        with self.assertRaises(sqlite3.IntegrityError): self.change(1,1,'invalid')
        self.assertEqual(self.db.execute('SELECT revision FROM dossier').fetchone(),(1,))
    def test_route_audit_before_commit(self):
        tree=ast.parse((Path(__file__).resolve().parents[1]/'app/routes/wedding.py').read_text())
        for name in ('create_dossier','update_dossier'):
            node=next(n for n in tree.body if isinstance(n,ast.AsyncFunctionDef) and n.name==name)
            audit=next(n.lineno for n in ast.walk(node) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='WeddingDossierAudit')
            commit=next(n.lineno for n in ast.walk(node) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='commit')
            self.assertLess(audit,commit)

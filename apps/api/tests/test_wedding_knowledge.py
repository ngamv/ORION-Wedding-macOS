import unittest
from collections import Counter
from app.wedding_knowledge import catalog
from app.agents.wedding_catalog import PROFILES
from app.knowledge import revision
class CatalogTests(unittest.TestCase):
    def test_count(self):
        rows=catalog(); self.assertEqual(len(rows),150); self.assertEqual(len({r['id'] for r in rows}),150); self.assertEqual(set(Counter(r['domain'] for r in rows).values()),{10}); self.assertEqual(len(Counter(r['domain'] for r in rows)),15)
    def test_agents(self):
        self.assertTrue(all(r['agent_id'] in {'wedding_'+p[0] for p in PROFILES} for r in catalog()))
    def test_drafts(self):
        for r in catalog():
            self.assertEqual(r['status'],'draft'); self.assertFalse(revision('Knowledge',r['title'],r['content'],r['source'])['validated'])
    def test_filter(self):
        self.assertEqual(len(catalog('JUR')),10); self.assertEqual(catalog('UNKNOWN'),[])

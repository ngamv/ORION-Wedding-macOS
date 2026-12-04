import unittest
from app.knowledge import revision
class KnowledgeTests(unittest.TestCase):
    def test_revision(self):
        a=revision('Knowledge','Budget','100 euros','Devis'); b=revision('Knowledge','Budget','200 euros','Devis',a)
        self.assertEqual(a['id'],b['id']); self.assertEqual(b['version'],2); self.assertFalse(b['validated']); self.assertEqual(a['content'],'100 euros')
    def test_type(self):
        with self.assertRaises(ValueError): revision('Unknown','a','b','c')
    def test_source(self):
        with self.assertRaises(ValueError): revision('Knowledge','a','b',' ')
    def test_relation(self):
        with self.assertRaises(ValueError): revision('Knowledge','a','b','c',relations=[{'type':'execute'}])
    def test_limit(self):
        with self.assertRaises(ValueError): revision('Knowledge','a','x'*24001,'c')

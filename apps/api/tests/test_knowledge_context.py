import unittest
from app.knowledge_context import build_context
class ContextTests(unittest.TestCase):
    def setUp(self):
        self.row=dict(id='a',version=2,title='Budget',content='100',source='Devis',validated=True)
    def test_selected(self):
        self.assertEqual(build_context([self.row],['a'])[0]['version'],2)
    def test_unvalidated(self):
        with self.assertRaises(ValueError): build_context([{**self.row,'validated':False}],['a'])
    def test_missing(self):
        with self.assertRaises(ValueError): build_context([],['a'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): build_context([self.row],['a','a'])
    def test_budget(self):
        with self.assertRaises(ValueError): build_context([self.row],['a'],1)

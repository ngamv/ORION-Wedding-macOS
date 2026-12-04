import unittest
from datetime import datetime, timezone, timedelta
from app.dynamic_context import build_dynamic_context

class DynamicTests(unittest.TestCase):
    def setUp(self):
        self.now=datetime(2026,12,1,tzinfo=timezone.utc)
        self.row=dict(id='a',version=2,kind='Budget',title='Budget',content='100',source='Devis',validated=True,observed_at=self.now.isoformat())
    def check(self, row):
        return build_dynamic_context([row],['a'],self.now)
    def test_valid(self): self.assertEqual(self.check(self.row)[0]['version'],2)
    def test_stale(self):
        with self.assertRaises(ValueError): self.check({**self.row,'observed_at':(self.now-timedelta(days=31)).isoformat()})
    def test_future(self):
        with self.assertRaises(ValueError): self.check({**self.row,'observed_at':(self.now+timedelta(days=1)).isoformat()})
    def test_missing_date(self):
        with self.assertRaises(ValueError): self.check({**self.row,'observed_at':None})
    def test_unvalidated(self):
        with self.assertRaises(ValueError): self.check({**self.row,'validated':False})
    def test_wrong_kind(self):
        with self.assertRaises(ValueError): self.check({**self.row,'kind':'Idea'})
    def test_duplicate(self):
        with self.assertRaises(ValueError): build_dynamic_context([self.row],['a','a'],self.now)
    def test_budget(self):
        with self.assertRaises(ValueError): build_dynamic_context([self.row],['a'],self.now,budget=1)
    def test_missing(self):
        with self.assertRaises(ValueError): build_dynamic_context([],['a'],self.now)

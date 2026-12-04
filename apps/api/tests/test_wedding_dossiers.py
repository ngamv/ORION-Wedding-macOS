import unittest
from datetime import date
from app.wedding_dossiers import snapshot

class DossierTests(unittest.TestCase):
    def test_recalculate(self):
        a=snapshot(date(2027,6,1),{},[1])
        b=snapshot(date(2027,6,2),{},[1])
        self.assertEqual(a['completed'],b['completed'])
        self.assertNotEqual(a['tasks'][0]['due_date'],b['tasks'][0]['due_date'])
    def test_duplicate(self):
        with self.assertRaises(ValueError): snapshot(date(2027,6,1),{},[1,1])
    def test_conditional(self):
        a=snapshot(date(2027,6,1),{},[])
        b=snapshot(date(2027,6,1),{'contrat_mariage':True},[])
        self.assertNotIn(52,[r['id'] for r in a['tasks']])
        self.assertIn(52,[r['id'] for r in b['tasks']])
    def test_inconsistent(self):
        with self.assertRaises(ValueError): snapshot(date(2027,6,1),{},[6])

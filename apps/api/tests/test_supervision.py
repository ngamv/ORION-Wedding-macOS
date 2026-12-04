import unittest
from datetime import datetime, timedelta
from app.supervision import fingerprint, utc_now

class SupervisionTests(unittest.TestCase):
    def test_digest_stable(self):
        self.assertEqual(fingerprint(1,'task',[{'a':1,'b':2}],[]),fingerprint(1,'task',[{'b':2,'a':1}],[]))
    def test_digest_changes(self):
        original=fingerprint(1,'task',[],[])
        for args in [(2,'task',[],[]),(1,'other',[],[]),(1,'task',[{}],[]),(1,'task',[],[{}])]:
            self.assertNotEqual(original,fingerprint(*args))
    def test_clock_is_naive_utc(self):
        self.assertIsNone(utc_now().tzinfo)
    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError): fingerprint(1,'task',[],[float('nan')])

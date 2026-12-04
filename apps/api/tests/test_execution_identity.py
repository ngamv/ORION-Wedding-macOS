import unittest
from app.execution_identity import execution_identity

class ExecutionIdentityTests(unittest.TestCase):
    def test_stable(self):
        self.assertEqual(execution_identity('retry-key-123456',1,'task',[{'a':1,'b':2}]), execution_identity('retry-key-123456',1,'task',[{'b':2,'a':1}]))
    def test_changed_request(self):
        base=execution_identity('retry-key-123456',1,'task',[])
        for args in [(2,'task',[]),(1,'other',[]),(1,'task',[{'a':1}])]:
            self.assertNotEqual(base,execution_identity('retry-key-123456',*args))
    def test_invalid_key(self):
        for key in ('short','x'*129,'a'*16+'\n',None):
            with self.assertRaises(ValueError): execution_identity(key,1,'task',[])

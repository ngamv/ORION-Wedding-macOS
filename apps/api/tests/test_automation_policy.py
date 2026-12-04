import unittest
from app.automation_policy import cron_trigger, validate_prompt, parse_event, allowed_agent, MAX_PAYLOAD

class AutomationPolicyTests(unittest.TestCase):
    def test_cron_fields(self):
        self.assertEqual(cron_trigger('0 9 * * mon', lambda **kw: kw)['timezone'], 'UTC')
        with self.assertRaises(ValueError): cron_trigger('0 9', lambda **kw: kw)
    def test_cron_factory_rejection(self):
        def reject(**kw): raise ValueError('invalid range')
        with self.assertRaises(ValueError): cron_trigger('99 9 * * *', reject)
    def test_prompt(self):
        self.assertEqual(validate_prompt('brief'), 'brief')
        for bad in (' ', None, 'x'*12001):
            with self.assertRaises(ValueError): validate_prompt(bad)
    def test_event(self):
        self.assertEqual(parse_event(b'{"prompt":"data"}'), {'prompt':'data'})
        for bad in (b'[]', b'bad', b'x'*(MAX_PAYLOAD+1)):
            with self.assertRaises(ValueError): parse_event(bad)
    def test_agent(self):
        self.assertTrue(allowed_agent('native', {'native':1}, set()))
        self.assertFalse(allowed_agent('private', {'private':1}, {'private'}))
        self.assertFalse(allowed_agent('missing', {}, set()))

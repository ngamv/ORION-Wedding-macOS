import unittest
from app.agents.workflow_optimizer import execute_steps
from app.execution_recovery import recovery_state

class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_marker_before_invocation(self):
        events=[]
        steps=[{'agent_id':'a'}]
        async def before(rows, marker):
            events.append('persist'); self.assertEqual(recovery_state(steps, rows+[marker], 'running')['state'],'manual_review')
        async def invoke(*args):
            events.append('invoke'); return 'A sufficiently detailed result for the task.'
        async def checkpoint(rows,status): events.append(status)
        await execute_steps(steps,'task',invoke,checkpoint,before_step=before)
        self.assertEqual(events,['persist','invoke','completed'])
    async def test_failed_persistence_prevents_execution(self):
        async def before(*args): raise OSError('disk')
        async def invoke(*args): self.fail('unexpected invocation')
        with self.assertRaises(OSError): await execute_steps([{'agent_id':'a'}],'task',invoke,invoke,before_step=before)
    def test_legacy_running_is_uncertain(self):
        self.assertEqual(recovery_state([{'agent_id':'a'}], [], 'running')['state'],'manual_review')

class DiagnosticTests(unittest.TestCase):
    def test_old_running_is_only_potentially_stalled(self):
        from datetime import datetime, timedelta
        from app.execution_recovery import recovery_diagnostic
        now = datetime(2026, 12, 1)
        result = recovery_diagnostic([{'agent_id':'a'}], [], 'running', now-timedelta(hours=1), now)
        self.assertTrue(result['potentially_stalled'])
        self.assertFalse(result['automatic_replay_allowed'])
    def test_recent_running(self):
        from datetime import datetime
        from app.execution_recovery import recovery_diagnostic
        now = datetime(2026, 12, 1)
        self.assertFalse(recovery_diagnostic([], [], 'running', now, now)['potentially_stalled'])
    def test_invalid_history_requires_review(self):
        from datetime import datetime
        from app.execution_recovery import recovery_diagnostic
        now = datetime(2026, 12, 1)
        result = recovery_diagnostic([], [{}], 'running', now, now)
        self.assertTrue(result['history_invalid'])
        self.assertFalse(result['automatic_replay_allowed'])

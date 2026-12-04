"""Static regression checks; HTTP authorization requires integration tests."""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'app' / 'routes'

def dependency(module, function):
    tree = ast.parse((ROOT / (module + '.py')).read_text())
    node = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == function)
    return {ast.unparse(d) for d in node.args.defaults}

class SecurityRoutes(unittest.TestCase):
    def test_global_operations_admin(self):
        for name in ('run_tool','analytics','public_status','get_metrics','export_analytics_pdf','ollama_pull','ollama_delete'):
            with self.subTest(name=name):
                self.assertIn('Depends(require_admin)', dependency('system', name))

    def test_retention_mutations(self):
        for name in ('set_retention','purge_old_tasks'):
            self.assertIn('Depends(require_not_readonly)', dependency('system', name))

    def test_api_key_mutations(self):
        for name in ('create_key','revoke_key'):
            self.assertIn('Depends(require_not_readonly)', dependency('api_keys', name))
        self.assertIn('Depends(get_current_user)', dependency('api_keys','list_keys'))

    def test_webhook_mutations(self):
        for name in ('create_webhook', 'toggle_webhook', 'delete_webhook'):
            self.assertIn('Depends(require_not_readonly)', dependency('webhooks', name))

    def test_presence_admin(self):
        self.assertIn('Depends(require_admin)', dependency('ws_router', 'get_presence'))

    def test_webhook_owner_filter(self):
        tree = ast.parse((ROOT / 'webhooks.py').read_text())
        node = next(n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == 'fire_webhooks')
        self.assertIn('Webhook.user_id == user_id', ast.unparse(node))
        self.assertEqual([a.arg for a in node.args.kwonlyargs], ['user_id'])

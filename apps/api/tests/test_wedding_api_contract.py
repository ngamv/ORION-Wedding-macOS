import ast
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
class WeddingAPIContract(unittest.TestCase):
    def test_registration(self):
        tree=ast.parse((ROOT/'main.py').read_text())
        self.assertTrue(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='include_router' and n.args and isinstance(n.args[0],ast.Name) and n.args[0].id=='wedding_router' for n in ast.walk(tree)))
    def test_permissions(self):
        tree=ast.parse((ROOT/'app/routes/wedding.py').read_text())
        funcs={n.name:n for n in tree.body if isinstance(n,ast.AsyncFunctionDef)}
        for name,permission in [('get_catalogue','get_current_user'),('get_queue','get_current_user'),('prepare_mission','require_not_readonly')]:
            self.assertTrue(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='Depends' and isinstance(n.args[0],ast.Name) and n.args[0].id==permission for n in funcs[name].args.defaults))
    def test_prompt_governance_permissions(self):
        tree=ast.parse((ROOT/'app/routes/wedding.py').read_text())
        funcs={n.name:n for n in tree.body if isinstance(n,ast.AsyncFunctionDef)}
        for name,permission in [('create_prompt_comparison','require_not_readonly'),('get_prompt_comparison','get_current_user'),('review_prompt_comparison','require_not_readonly')]:
            node=funcs[name]
            self.assertTrue(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='Depends' and isinstance(n.args[0],ast.Name) and n.args[0].id==permission for n in node.args.defaults))
            self.assertTrue(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id in ('read_dossier','dossier_improvement_proposals') for n in ast.walk(node)))

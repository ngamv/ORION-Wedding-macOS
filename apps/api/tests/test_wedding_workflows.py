import unittest
from app.wedding_workflows import prepare_run
from app.wedding_skills import catalog

class WeddingWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.skill=catalog()[0]
        self.steps=[{'agent_id':self.skill['agent_id']},{'agent_id':'wedding_brief'}]
        self.selection={0:{'id':self.skill['id'],'version':self.skill['version'],'inputs':{k:'test' for k in self.skill['required_inputs']}}}
    def test_context(self):
        c=prepare_run(self.steps,self.selection,{'x':{'id':'x','version':1}}, {},True)
        self.assertEqual(c[0]['wedding_skill']['id'],self.skill['id'])
        self.assertNotIn('wedding_skill',c[1]); self.assertEqual(c[1]['validated_knowledge'][0]['id'],'x')
    def test_approval(self):
        with self.assertRaises(ValueError): prepare_run(self.steps,{}, {},{},False)
    def test_nonwedding(self):
        with self.assertRaises(ValueError): prepare_run([{'agent_id':'seo'}],{}, {},{},True)
    def test_wrong_step(self):
        with self.assertRaises(ValueError): prepare_run(self.steps,{1:self.selection[0]}, {},{},True)
    def test_overlap(self):
        with self.assertRaises(ValueError): prepare_run(self.steps,{}, {'x':{}},{'x':{}},True)

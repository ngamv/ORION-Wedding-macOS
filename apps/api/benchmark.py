"""Offline regression runner. No LLM, database or external actions."""
import argparse, json, platform, sys, time, unittest
from pathlib import Path
MODULES = ['test_agent_quality','test_learning','test_evaluator','test_prompt_optimizer','test_workflow_optimizer','test_adaptive','test_benchmark','test_knowledge','test_knowledge_context','test_dynamic_context','test_wedding_catalog','test_wedding_knowledge','test_wedding_skills','test_wedding_workflows','test_automation_policy','test_supervision','test_reliability','test_execution_identity','test_execution_recovery','test_security_routes','test_wedding_tasks','test_wedding_execution','test_wedding_api_contract','test_wedding_dossiers','test_wedding_audit_sqlite','test_wedding_automation','test_wedding_registry','test_wedding_run','test_wedding_mission_store','test_wedding_coordination','test_wedding_sequence_store','test_wedding_knowledge_context','test_wedding_feedback','test_wedding_improvement','test_prompt_comparison','test_prompt_comparison_store','test_prompt_review_store']
def test_ids(suite):
    return sorted(t.id() for group in suite for t in (test_ids_flat(group)))

def test_ids_flat(node):
    if isinstance(node, unittest.TestSuite):
        for child in node:
            yield from test_ids_flat(child)
    else:
        yield node

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',default='benchmark-report.json'); parser.add_argument('--baseline'); args=parser.parse_args()
    root=Path(__file__).resolve().parent
    sys.path.insert(0,str(root/'tests'))
    suite=unittest.defaultTestLoader.loadTestsFromNames(MODULES)
    ids=test_ids(suite)
    start=time.perf_counter(); result=unittest.TextTestRunner(verbosity=2).run(suite)
    report=dict(schema=2,test_ids=ids,scope='offline_unit_tests',python=platform.python_version(),platform=platform.system(),tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),seconds=round(time.perf_counter()-start,6),passed=result.wasSuccessful() and not result.skipped)
    if args.baseline:
        old=json.loads(Path(args.baseline).read_text(encoding='utf-8'))
        report['comparison_passed']=old.get('schema') in (1,2) and old.get('scope')==report['scope'] and old.get('passed') is True and report['tests']>=old['tests'] and report['passed']
        if old.get('schema')==2:
            report['missing_tests']=sorted(set(old.get('test_ids',[]))-set(ids))
            report['comparison_passed'] &= not report['missing_tests'] and bool(old.get('test_ids'))
        report['comparison_mode']='test_ids' if old.get('schema')==2 else 'count_only_legacy'
    Path(args.output).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return 0 if report['passed'] and report.get('comparison_passed',True) else 1
if __name__=='__main__': raise SystemExit(main())

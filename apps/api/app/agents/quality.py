"""Deterministic output checks; not a factual accuracy score."""
import re


def assess_output(value: str) -> dict:
    issues = []
    if not isinstance(value, str) or not value.strip():
        issues.append('empty_output')
    elif re.search(r'^\s*OUTIL\s*:', value, re.I | re.M):
        issues.append('unresolved_tool_request')
    return {'status': 'review_required' if issues else 'format_passed',
            'issues': issues, 'human_validated': False,
            'scope': 'format_only'}

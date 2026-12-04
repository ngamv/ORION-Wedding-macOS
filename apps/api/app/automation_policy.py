"""Shared, deterministic validation for scheduled and inbound jobs."""
import json

MAX_PROMPT = 12000
MAX_PAYLOAD = 32768

def cron_trigger(expr, factory):
    parts = expr.split()
    if len(parts) != 5:
        raise ValueError('Cron: cinq champs attendus')
    return factory(minute=parts[0], hour=parts[1], day=parts[2], month=parts[3], day_of_week=parts[4], timezone='UTC')

def validate_prompt(prompt):
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > MAX_PROMPT:
        raise ValueError('Instruction vide ou trop longue')
    return prompt

def parse_event(raw):
    if len(raw) > MAX_PAYLOAD:
        raise ValueError('Événement trop volumineux')
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError('Objet JSON attendu')
    return data

def allowed_agent(agent_id, registry, custom_ids):
    return agent_id in registry and agent_id not in custom_ids

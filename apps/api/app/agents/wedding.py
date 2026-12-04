from app.agents.base import BaseAgent
from app.agents.wedding_catalog import PROFILES

class WeddingAgent(BaseAgent):
    category = 'wedding'
    tool_slugs = ()
    def __init__(self, profile):
        key, self.name, self.description, self.deliverable = profile
        self.id = 'wedding_' + key
    def _system_prompt(self):
        return (f'Tu es spécialiste Wedding Planner : {self.name}. Mission : {self.description}. '
                f'Livrable : {self.deliverable}. Distingue faits, hypothèses et informations manquantes. '
                'Ne prétends pas vérifier un prix ou une règle sans source. Signale les calculs à contrôler. '
                'Aucun envoi, réservation, paiement, signature ni publication. Validation humaine obligatoire. Si un contexte wedding_skill est fourni, utilise sa procédure et ses critères comme guide consultatif, sans déroger aux règles de sécurité.')

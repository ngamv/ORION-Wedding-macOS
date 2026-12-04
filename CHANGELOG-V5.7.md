# V5.7 — Comparaison supervisée
Module hors ligne app/agents/prompt_comparison.py : comparaison de notes appariées fournies, empreintes SHA-256, rejet des doublons et notes invalides. Seuil provisoire : cinq cas, aucune régression, gain strict. Aucun appel Ollama, aucune activation, aucune intégration API ou persistance des comparaisons. 163 tests réussis, non-régression par identifiants.

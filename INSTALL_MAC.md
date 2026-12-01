# ORION Wedding V6.0 — Kit macOS

Préversion, données fictives uniquement. Installation distincte des anciennes versions (projet Docker orion-wedding-v6-mac). Aucun transfert de données automatique.

1. Menu Apple > À propos de ce Mac : vérifier puce, RAM et version macOS. 16 Go RAM et 40 Go libres conseillés, Apple Silicon préféré.
2. Installer Docker Desktop adapté à la puce : https://docs.docker.com/desktop/setup/install/mac-install/ ; vérifier conditions de licence. Installer Ollama : https://ollama.com/download/mac (macOS 14+ et version compatible). Ouvrir les deux applications et accepter leurs demandes initiales. Installer leur CLI si demandé.
3. Décompresser dans Documents, ouvrir Terminal, saisir `cd ` (avec espace), glisser le dossier Wedding Player dans Terminal puis Entrée. Exécuter `bash Demarrer-ORION.command`. Le téléchargement du modèle et la construction Docker nécessitent Internet. Ne pas lancer un ancien ORION en même temps (port 80, 8025, 8081).
4. Ouvrir http://localhost ; utilisateur admin. Pour lire le mot de passe initial sur le Mac uniquement : `grep '^ADMIN_PASSWORD=' .env`. Ne pas partager le fichier. Si .env préexiste avec un autre format, le script s'arrête sans l'écraser. Ne pas supprimer un ancien volume pour réinitialiser un mot de passe.
5. Exécuter `bash Diagnostic-ORION.command`. Vérifier santé HTTP, ollama:true, modèle présent, pip check, aiosqlite et benchmark. Le rapport benchmark-mac.json est copié sur le Mac. La réponse Ollama doit être contrôlée manuellement : ce test CLI n'est pas un test agent de bout en bout.
6. Arrêt : `bash Arreter-ORION.command` ; redémarrage : script de démarrage. Ne jamais utiliser down -v : risque de perte de données. Le stockage Docker est persistant, mais ce n'est pas une sauvegarde indépendante.
7. Si erreur, utiliser `docker compose -p orion-wedding-v6-mac -f docker-compose.prod.yml logs --tail=100` et masquer les données privées avant partage. Ne pas exposer les ports sur Internet. Aucun service cloud n'est requis pour le modèle local ; les autres outils réseau ne sont pas audités, ne pas les activer avec de vraies données.

Python, Node, SQLite, FastAPI et React sont installés dans les images. Git et VS Code facultatifs. n8n et canaux externes non nécessaires au démarrage.

## Reste à faire
P0 : construire réellement sur Mac (ARM/Intel), vérifier dépendances et HTTP authentifié, test métier Ollama via API, isolation des dossiers, concurrence et reprise, sauvegarde externe/restauration, audit sécurité avant données réelles.
P0 : gestion versionnée des prompts, retour arrière, comparaison réelle avant/après. Activation automatique toujours interdite.
P1 : supervision CEO/CIO, dashboard des missions et évaluations, contrôle des 20 workflows Wedding, 30 skills, 150 fiches brouillons à sourcer, validation des règles administratives.
P2 : n8n, Telegram, WhatsApp, Pinterest, notifications avec consentement et autorisation, tests de confidentialité.

## Vérification du kit
Scripts contrôlés syntaxiquement sous Linux ; Docker et macOS non exécutés ici. La V6.0 contient un rapport historique de 170 tests hors ligne ; ce n'est pas un résultat de test sur Mac. Les versions des dépendances restent celles de V6.0, leur disponibilité et compatibilité restent à confirmer par la construction.

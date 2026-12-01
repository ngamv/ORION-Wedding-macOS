#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="/usr/local/bin:/opt/homebrew/bin:$HOME/.docker/bin:$PATH"
[[ $(uname -s) == Darwin ]] || { echo 'macOS requis'; exit 1; }
echo "Mac : $(uname -m) ; RAM : $(($(sysctl -n hw.memsize)/1073741824)) Gio"
sw_vers
command -v docker >/dev/null || { open https://docs.docker.com/desktop/setup/install/mac-install/; exit 1; }
command -v ollama >/dev/null || { open https://ollama.com/download/mac; exit 1; }
open -a Docker
open -a Ollama
for ((i=0;i<60;i++)); do docker info >/dev/null 2>&1 && break; sleep 2; done
docker info >/dev/null 2>&1 || { echo 'Docker non disponible'; exit 1; }
for ((i=0;i<30;i++)); do curl -fsS http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break; sleep 2; done
curl -fsS http://127.0.0.1:11434/api/tags >/dev/null
if [[ ! -e .env ]]; then
 (umask 077; printf 'JWT_SECRET=%s\nADMIN_PASSWORD=%s\n' "$(openssl rand -hex 32)" "$(openssl rand -hex 16)" > .env)
fi
chmod 600 .env
grep -Eq '^JWT_SECRET=[a-fA-F0-9]{64}$' .env || { echo 'JWT_SECRET invalide'; exit 1; }
grep -Eq '^ADMIN_PASSWORD=[a-fA-F0-9]{32}$' .env || { echo 'ADMIN_PASSWORD absent ou non conforme au format du kit'; exit 1; }
export BIND_ADDRESS=127.0.0.1 NTFY_BIND_ADDRESS=127.0.0.1 AUTH_ENABLED=true LLM_PROVIDER=ollama
export OLLAMA_BASE_URL=http://host.docker.internal:11434 CORS_ORIGINS=http://localhost
export OPENAI_API_KEY='' ANTHROPIC_API_KEY='' OPENAI_BASE_URL='' OLLAMA_MODEL=qwen2.5:3b
export GITHUB_TOKEN='' VERCEL_TOKEN='' SMTP_HOST='' SMTP_USER='' SMTP_PASSWORD='' NTFY_TOKEN=''
# Stable project name across start/stop/diagnostics; separate from old installations.
export COMPOSE_PROJECT_NAME=orion-wedding-v6-mac
ollama pull "$OLLAMA_MODEL"
docker compose -f docker-compose.prod.yml config --quiet
docker compose -f docker-compose.prod.yml up -d --build --wait --wait-timeout 300
curl -fsS http://localhost/api/system/health
printf '\n'
open http://localhost
echo 'Compte initial : admin ; mot de passe dans .env (premiere installation).'

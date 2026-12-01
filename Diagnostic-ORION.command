#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="/usr/local/bin:/opt/homebrew/bin:$HOME/.docker/bin:$PATH"
export COMPOSE_PROJECT_NAME=orion-wedding-v6-mac
sw_vers
uname -m
df -h .
docker compose -f docker-compose.prod.yml ps
curl -fsS http://localhost/api/system/health; printf '\n'
docker compose -f docker-compose.prod.yml exec -T api python -m pip check
docker compose -f docker-compose.prod.yml exec -T api python -c 'import aiosqlite; print(aiosqlite.__version__)'
docker compose -f docker-compose.prod.yml exec -T api python benchmark.py --baseline benchmark-v6.0-report.json --output /tmp/benchmark-mac.json
docker compose -f docker-compose.prod.yml cp api:/tmp/benchmark-mac.json ./benchmark-mac.json
ollama run qwen2.5:3b 'Reponds uniquement : ORION operationnel'

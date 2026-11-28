#!/usr/bin/env bash
set -euo pipefail

project_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
compose_file="$project_root/docker-compose.yml"

# Docker Desktop's Windows client also works when WSL integration is disabled.
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  docker_client=(docker)
elif command -v docker.exe >/dev/null 2>&1; then
  docker_client=(docker.exe)
  compose_file="$(wslpath -w "$compose_file")"
else
  echo 'Start Docker Desktop and enable WSL integration, or install Docker Engine.' >&2
  exit 1
fi

exec "${docker_client[@]}" compose -p flagsmith-agent-checks -f "$compose_file" "$@"

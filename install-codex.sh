#!/usr/bin/env bash
set -euo pipefail

CODEX_SKILLS_DIR="${1:-${HOME}/.codex/skills}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

mkdir -p "${CODEX_SKILLS_DIR}"
cp -R "${REPO_ROOT}/skills/learn-graph-setup" "${CODEX_SKILLS_DIR}/"
cp -R "${REPO_ROOT}/skills/learn-graph-session" "${CODEX_SKILLS_DIR}/"

echo "Installed learn-graph-setup and learn-graph-session skills to ${CODEX_SKILLS_DIR}"
echo "Next: paste the macOS/Linux block from codex.config.toml.example into ~/.codex/config.toml,"
echo "and run './.venv/bin/python server/main.py --web' for the live browser dashboard."

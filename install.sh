#!/usr/bin/env bash
set -euo pipefail

PLUGIN_ROOT="${HOME}/.gemini/config/plugins/learn-graph"
SEED_WORKSPACE=""
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --plugin-root) PLUGIN_ROOT="$2"; shift 2 ;;
    --seed-workspace) SEED_WORKSPACE="$2"; shift 2 ;;
    *) echo "Unknown argument: $1" >&2; exit 1 ;;
  esac
done

HTML_SOURCE="${REPO_ROOT}/ui/dashboard.html"
if command -v npm >/dev/null 2>&1 && [[ -d "${REPO_ROOT}/ui/node_modules" ]]; then
  echo "Building single-file UI bundle..."
  (cd "${REPO_ROOT}/ui" && npm run build)
  cp "${REPO_ROOT}/ui/dist/index.html" "${HTML_SOURCE}"
elif [[ ! -f "${HTML_SOURCE}" ]]; then
  echo "Building single-file UI bundle (installing npm deps)..."
  (cd "${REPO_ROOT}/ui" && npm install && npm run build)
  cp "${REPO_ROOT}/ui/dist/index.html" "${HTML_SOURCE}"
else
  echo "Using prebuilt ui/dashboard.html (install Node & run npm run build in ui/ to rebuild)."
fi

echo "Installing plugin files to ${PLUGIN_ROOT}..."
mkdir -p "${PLUGIN_ROOT}/server" "${PLUGIN_ROOT}/ui" "${PLUGIN_ROOT}/assets" "${PLUGIN_ROOT}/skills"

cp "${REPO_ROOT}/plugin.json" "${PLUGIN_ROOT}/"
cp "${REPO_ROOT}/README.md" "${PLUGIN_ROOT}/"
cp "${REPO_ROOT}/run-server.sh" "${PLUGIN_ROOT}/"
chmod +x "${PLUGIN_ROOT}/run-server.sh"
cp -R "${REPO_ROOT}/assets/." "${PLUGIN_ROOT}/assets/"
cp "${REPO_ROOT}/server/"*.py "${PLUGIN_ROOT}/server/"
cp "${HTML_SOURCE}" "${PLUGIN_ROOT}/ui/dashboard.html"
cp -R "${REPO_ROOT}/skills/." "${PLUGIN_ROOT}/skills/"

cat > "${PLUGIN_ROOT}/mcp_config.json" <<'EOF'
{
  "mcpServers": {
    "dashboard": {
      "command": "bash",
      "args": [
        "${PLUGIN_ROOT}/run-server.sh",
        "--data-dir",
        "${PLUGIN_DATA}",
        "--html-path",
        "${PLUGIN_ROOT}/ui/dashboard.html"
      ]
    }
  }
}
EOF

VENV_PY="${PLUGIN_ROOT}/.venv/bin/python"
if [[ ! -x "${VENV_PY}" ]]; then
  echo "Creating self-contained Python venv in ${PLUGIN_ROOT}/.venv..."
  python3 -m venv "${PLUGIN_ROOT}/.venv"
  "${PLUGIN_ROOT}/.venv/bin/pip" install "mcp>=1.10.0"
fi

if [[ -n "${SEED_WORKSPACE}" && -d "${SEED_WORKSPACE}/learn" ]]; then
  echo "Registering initial workspace: ${SEED_WORKSPACE}"
  DATA_DIR="${HOME}/.gemini/antigravity/plugin_data/learn-graph"
  mkdir -p "${DATA_DIR}"
  "${VENV_PY}" -c "import sys; sys.path.insert(0, '${PLUGIN_ROOT}'); from pathlib import Path; from server.storage import WorkspaceRegistry; WorkspaceRegistry(Path('${DATA_DIR}'), '${SEED_WORKSPACE}')"
fi

echo "Done! Learn Graph installed at ${PLUGIN_ROOT}"

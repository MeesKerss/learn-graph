# Learn Graph

An interactive **Knowledge Graph**, **Curriculum Mastery Dashboard**, **Confidence Calibration Analytics**, and **Retention / Retest Tracker** built on top of plain Markdown + JSONL `learn/` workspaces.

Works with **Antigravity** (native MCP App side pane and sidebar), **Claude Code**, **Codex CLI**, and any browser via `--web` mode. A prebuilt single-file UI (`ui/dashboard.html`) is included so Python-only users do not need Node.js to run it.

## Try the Demo in 10 Seconds

Clone the repo and launch `--web` against the bundled `examples/demo-course` workspace (Python 3.11+ only, no Node required):

```bash
python -m venv .venv
# Windows: .venv\Scripts\pip install "mcp>=1.10.0"
# macOS/Linux: .venv/bin/pip install "mcp>=1.10.0"

# Windows:
.venv\Scripts\python server/main.py --web --default-workspace examples/demo-course

# macOS / Linux:
.venv/bin/python server/main.py --web --default-workspace examples/demo-course
```

Your browser opens at `http://127.0.0.1:8765` with a populated Knowledge Graph, strand progress bars, calibration buckets, open misconceptions, and clickable session logs.

---

## Features

- **Single source of truth:** Reads directly from `learn/curriculum.md`, `learn/graph/*.md`, `learn/ledger.jsonl`, `learn/frontier.md`, and `learn/sessions/*.md`. No separate database required.
- **4 Dashboard Views:**
  1. **Overview:** Overall mastery %, optional projected exam grade, calibration %, retention freshness %, and per-strand segmented progress cards.
  2. **Knowledge Graph:** Zoomable, pannable SVG DAG of propositions grouped by strand with prerequisite arrows (`follows` / `supports`), color-coded mastery %, and a clickable node inspector.
  3. **Calibration & Gaps:** Brier calibration %, predicted confidence vs actual accuracy buckets, 4-quadrant breakdown, open misconceptions list, and retest watchlist.
  4. **Sessions:** Daily activity chart, clickable session logs, and a 1-click `learn/review-sheet.md` generator.
- **Structured MCP Tools:** `open_dashboard`, `log_attempt`, `upsert_proposition`, and `get_learning_summary`.
- **Upgraded Learning Skills:** `learn-graph-setup` and `learn-graph-session` with `deep` / `sprint` / `cram` pacing modes and 1-line concrete examples by default.

---

## Setup by Harness

### 1. Antigravity (Native Live Side Pane + Sidebar MCP App)

**Windows (PowerShell):**
```powershell
.\install.ps1 -SeedWorkspace "C:\path\to\your_course"
```

**macOS / Linux:**
```bash
chmod +x install.sh
./install.sh --seed-workspace /path/to/your_course
```

Open **Learn Graph** from the side pane **`+`** menu or full-screen from the left sidebar.

### 2. Claude Code

Load this repo as a local plugin (`.claude-plugin/plugin.json` + `.mcp.json` included):
```bash
claude --plugin-dir /path/to/learn-graph
```
*(On macOS/Linux, edit `.mcp.json` to invoke `bash` with `${CLAUDE_PLUGIN_ROOT}/run-server.sh` instead of `cmd.exe`.)*

Run `--web` in a second terminal for the live auto-refreshing browser dashboard:
```bash
python server/main.py --web --default-workspace /path/to/your_course
```

### 3. Codex CLI

Install the skills into `~/.codex/skills/`:

**Windows:**
```powershell
.\install-codex.ps1
```

**macOS / Linux:**
```bash
chmod +x install-codex.sh
./install-codex.sh
```

Paste the matching block from [codex.config.toml.example](codex.config.toml.example) into `~/.codex/config.toml` for the MCP tools, and run `server/main.py --web` alongside Codex. In `--web` mode, the dashboard auto-refreshes every 4 seconds and clicking **Learn / Practice / Repair Now** copies the exact prompt to your clipboard.

---

## Optional Curriculum Metadata

Strands in `learn/curriculum.md` stay 100% compatible with `learn-harness` and accept optional tags for accurate coverage and exam grade projections:

```markdown
Exam structure: 9 points total + 1 base = 10 (5.5 pass = 4.5/9 points).

1. `dynamic-programming`: Optimal substructure and bottom-up tables [weight: 2.5] [target: 4]. Goal: Formulate and solve tables by hand.
```

---

## Development & Tests

```bash
# Run Python unit, MCP, and --web HTTP security tests
pytest -v

# Rebuild the prebuilt single-file UI bundle (requires Node 20+)
cd ui
npm install
npm run build
cp dist/index.html dashboard.html
```

---

## Attribution & License

The underlying learning methodology (binary-search probing, minimal plan maps, predict/teach/check, and plain Markdown/JSONL graph and ledger records) is adapted from:
- [learnharness](https://github.com/amosblomqvist/learnharness) by Amos Blomqvist
- [learn-harness](https://github.com/joshuaoliphant/claude-plugins) by Joshua Oliphant (`skills/*/references/doctrine.md` and skill templates)

Licensed under the [MIT License](LICENSE).

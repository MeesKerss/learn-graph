# Learn Graph

An interactive **Knowledge Graph**, **Curriculum Mastery Dashboard**, **Confidence Calibration Analytics**, and **Retention / Retest Tracker** built on top of plain Markdown + JSONL `learn/` workspaces.

Works with **Antigravity** (native MCP App side pane and sidebar), **Claude Code**, **Codex CLI**, and any browser via `--web` mode. A prebuilt single-file UI (`ui/dashboard.html`) is included so Python-only users do not need Node.js to run it.

---

## Dashboard Preview (`examples/demo-course`)

### Overview & Curriculum Mastery
Track overall mastery %, optional projected exam grade against your pass line, Brier confidence calibration %, retention freshness, and per-strand segmented progress cards with 1-click **Learn** / **Practice** / **Graph** actions.

![Overview & Curriculum Mastery](docs/screenshots/overview.png)

### Interactive Knowledge Graph
Explore every proposition as a zoomable, pannable prerequisite DAG grouped by strand. Click any node to inspect its definition, source citation, prerequisite links, attempt history, and open misconceptions.

![Interactive Knowledge Graph](docs/screenshots/knowledge-graph.png)

### Confidence Calibration & Misconception Tracker
Compare predicted confidence % against actual accuracy across 5 buckets, spot overconfident traps versus honest gaps, and launch targeted repairs on open misconceptions and due retests.

![Confidence Calibration and Gaps](docs/screenshots/calibration.png)

---

## The Skill in Action

Learn Graph pairs the visual dashboard with two structured learning skills (`learn-graph-setup` and `learn-graph-session`). Every session follows a disciplined loop: **probe your edge -> approve a minimal plan -> predict, teach, check one step at a time -> log live to the dashboard**.

### 1. Start a subject (`learn-graph-setup`)
> **You:** `set up learn graph for Algorithms & Data Structures`
>
> **Agent:** Reads your local slides/notes, drafts `learn/curriculum.md` with strands (plus optional `[weight: X]` and `[target: N]` tags), creates `learn/graph/`, `learn/sessions/`, `learn/ledger.jsonl`, and opens the live **Learn Graph** dashboard in the side pane.

### 2. Run a Lesson (`learn-graph-session`)
> **You:** `learn graphs-shortest-paths`
>
> **Agent:** Opens with a quick probe, presents a Mermaid `graph TD` plan map for approval, and teaches one step at a time with 1-line concrete examples:
>
> **Check**
> Does Dijkstra's algorithm always find shortest paths on a directed acyclic graph (DAG) that contains negative edge weights (and no negative cycles)? Reply as `answer / confidence % / thinking`.
>
> **You:** `yes because there are no negative cycles / 85% / negative cycles are the only thing that makes paths loop infinitely`
>
> **Agent:** Calls `log_attempt` (updating the dashboard live: `p-dijkstra-nonnegative` turns red as an **85% high-confidence misconception**, drops the strand score, and queues a fresh-surface retest). Repairs immediately with a 3-node triangle counterexample (`A -> B (2)`, `A -> C (3)`, `C -> B (-5)`), where Dijkstra locks in `B = 2` before ever exploring `C -> B`.

### 3. Targeted Practice & Review Sheets
- Click **Repair Now** or **Run Retests** directly in the dashboard (sends `practice p-dijkstra-nonnegative` into Antigravity chat, or copies the prompt to your clipboard in `--web` mode for Claude Code / Codex).
- Click **Review Sheet** (or say `generate my review sheet`) to compile all mapped propositions, open misconceptions, and personal study notes into `learn/review-sheet.md`.

---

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

Your browser opens at `http://127.0.0.1:8765` with the exact demo workspace shown in the screenshots above.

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

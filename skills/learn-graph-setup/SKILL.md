---
name: learn-graph-setup
description: >
  Bootstrap a Learn Graph workspace for one subject with curriculum strands, optional exam weights
  and node targets, knowledge graph, ledger, and live visual dashboard. Use when the user says
  "set up learn graph", "set up a learning dashboard for <subject>", or starts a new subject folder.
---

# Learn Graph Setup

## Goal

Turn a project folder into a tracked learning workspace (`learn/`) with a visual Knowledge Graph
and Mastery Dashboard ready from the first message.

## Hard rules

- **Never overwrite** an existing `learn/` directory, ledger, or graph file. Report what exists and
  ask before merging.
- **Keep the doctrine subject-neutral.** Subject specifics belong in `learn/curriculum.md` and
  `AGENTS.md`.
- **Propose, then write.** Show the drafted curriculum (with strands, optional `[weight: X]` and
  `[target: N]` tags) and pacing mode before creating files.

## Workflow

1. **Check for an existing `learn/` directory** in the active workspace.
2. **Pin the subject and goal** (one question per turn): subject, objective (exam, project, role),
   pacing mode (`deep`, `sprint`, or `cram`), and primary sources in the folder. Inspect local
   sources before drafting strands.
3. **Draft `learn/curriculum.md`**:
   - 4 to 8 strands (`graph/<slug>.md`).
   - Add optional `[weight: <points>]` (for exam-weighted readiness) and `[target: <N>]` (expected
     core concepts in that strand so mastery percentages reflect real coverage).
   - Mark status as `HYPOTHESIS until the first probe`.
4. **Create `learn/`**:
   - `learn/HARNESS.md` (from `../learn-graph-session/references/doctrine.md`)
   - `learn/graph/`, `learn/sessions/`, empty `learn/ledger.jsonl`
   - `learn/profile.md` (include `Pacing: deep | sprint | cram` and `Examples: include 1-line concrete examples`)
   - `learn/curriculum.md`, `learn/frontier.md`, `learn/session-feedback.md`
5. **Open the live dashboard**: call the `open_dashboard` MCP tool with the workspace path so the
   workspace is registered in the Learn Graph side pane and sidebar.
6. **Propose the first session**: a fast probe-only Lesson ("Map my edge") to establish floors and
   ceilings across all strands.

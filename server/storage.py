"""Workspace registry and validated write helpers for learn/ files."""

from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from .parser import find_learn_root

VALID_KINDS = {"probe", "predict", "check", "problem", "retest", "field", "observation"}
VALID_VERDICTS = {"correct", "partial", "wrong", "dontknow", "met", "partly", "missed"}
VALID_LEVELS = {"solid", "shaky", "accepted", "resisted", "not-yet-engaged"}
VALID_MISSES = {"no-recall", "wrong-idea", "bad-run", "slip", "misconception"}


class WorkspaceRegistry:
    """Stores known learning workspace paths in ${PLUGIN_DATA}/workspaces.json."""

    def __init__(self, data_dir: Path, default_workspace: str | None = None) -> None:
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.registry_file = self.data_dir / "workspaces.json"
        self._state = self._load()
        if default_workspace:
            self.register(default_workspace, make_active=False)

    def _load(self) -> dict[str, Any]:
        if self.registry_file.is_file():
            try:
                obj = json.loads(self.registry_file.read_text(encoding="utf-8"))
                if isinstance(obj, dict):
                    return {
                        "active": obj.get("active"),
                        "workspaces": list(obj.get("workspaces", [])),
                    }
            except json.JSONDecodeError:
                pass
        return {"active": None, "workspaces": []}

    def _save(self) -> None:
        self.registry_file.write_text(json.dumps(self._state, indent=2), encoding="utf-8")

    def register(self, workspace_path: str | Path, make_active: bool = True) -> str | None:
        learn_root = find_learn_root(workspace_path)
        if learn_root is None:
            return None
        ws_str = str(learn_root.parent)
        existing = self._state["workspaces"]
        if ws_str not in existing:
            existing.append(ws_str)
        if make_active or not self._state.get("active"):
            self._state["active"] = ws_str
        self._save()
        return ws_str

    def list_workspaces(self) -> list[dict[str, str]]:
        # Filter to workspaces that still exist and have a learn/ folder
        valid: list[dict[str, str]] = []
        changed = False
        kept: list[str] = []
        for ws in self._state["workspaces"]:
            lr = find_learn_root(ws)
            if lr is not None:
                kept.append(ws)
                valid.append({"path": ws, "name": Path(ws).name})
            else:
                changed = True
        if changed:
            self._state["workspaces"] = kept
            if self._state.get("active") not in kept:
                self._state["active"] = kept[0] if kept else None
            self._save()
        return valid

    def resolve(self, requested: str | None = None) -> str | None:
        if requested:
            reg = self.register(requested, make_active=True)
            if reg:
                return reg
            return None
        # Try cwd first if it contains learn/
        cwd_learn = find_learn_root(Path.cwd())
        if cwd_learn is not None:
            return self.register(cwd_learn.parent, make_active=True)
        # Fall back to active registered workspace
        active = self._state.get("active")
        if active and find_learn_root(active) is not None:
            return active
        valid = self.list_workspaces()
        if valid:
            self._state["active"] = valid[0]["path"]
            self._save()
            return valid[0]["path"]
        return None


def append_ledger_entry(
    workspace_path: str | Path,
    session: str,
    node: str,
    kind: str,
    verdict: str | None = None,
    confidence: int | None = None,
    level: str | None = None,
    hint_level: int | None = None,
    miss: str | None = None,
    note: str = "",
    entry_date: str | None = None,
) -> dict[str, Any]:
    learn_root = find_learn_root(workspace_path)
    if learn_root is None:
        raise FileNotFoundError(f"No learn/ directory under {workspace_path}")
    if kind not in VALID_KINDS:
        raise ValueError(f"Invalid kind '{kind}'. Must be one of {sorted(VALID_KINDS)}")
    if verdict is not None and verdict not in VALID_VERDICTS:
        raise ValueError(f"Invalid verdict '{verdict}'. Must be one of {sorted(VALID_VERDICTS)}")
    if level is not None and level not in VALID_LEVELS:
        raise ValueError(f"Invalid level '{level}'. Must be one of {sorted(VALID_LEVELS)}")
    if miss is not None and miss not in VALID_MISSES:
        raise ValueError(f"Invalid miss '{miss}'. Must be one of {sorted(VALID_MISSES)}")
    if confidence is not None and not (0 <= confidence <= 100):
        raise ValueError("confidence must be between 0 and 100")
    if hint_level is not None and not (0 <= hint_level <= 6):
        raise ValueError("hint_level must be between 0 and 6")

    record: dict[str, Any] = {
        "date": entry_date or date.today().isoformat(),
        "session": session,
        "node": node if node.startswith("p-") else f"p-{node}",
        "kind": kind,
    }
    if verdict is not None:
        record["verdict"] = verdict
    if confidence is not None:
        record["confidence"] = int(confidence)
    if level is not None:
        record["level"] = level
    if hint_level is not None:
        record["hint_level"] = int(hint_level)
    if miss is not None:
        record["miss"] = miss
    if note:
        record["note"] = note.strip()

    ledger_path = learn_root / "ledger.jsonl"
    existing = ledger_path.read_text(encoding="utf-8") if ledger_path.is_file() else ""
    prefix = "" if (not existing or existing.endswith("\n")) else "\n"
    with ledger_path.open("a", encoding="utf-8") as f:
        f.write(prefix + json.dumps(record, ensure_ascii=False) + "\n")
    return record


def upsert_proposition_entry(
    workspace_path: str | Path,
    strand: str,
    slug: str,
    statement: str,
    source: str,
    session: str,
    follows: list[str] | None = None,
    supports: list[str] | None = None,
) -> Path:
    learn_root = find_learn_root(workspace_path)
    if learn_root is None:
        raise FileNotFoundError(f"No learn/ directory under {workspace_path}")

    node_slug = slug if slug.startswith("p-") else f"p-{slug}"
    graph_dir = learn_root / "graph"
    graph_dir.mkdir(parents=True, exist_ok=True)
    graph_file = graph_dir / f"{strand}.md"

    title = " ".join(w.capitalize() for w in re.split(r"[-_]+", strand) if w)
    text = graph_file.read_text(encoding="utf-8") if graph_file.is_file() else f"# {title}\n"

    # Build normalized block
    def _build_block(seen_list: list[str]) -> str:
        lines = [f"### {node_slug}", statement.strip()]
        if follows:
            lines.append(f"follows: {', '.join(follows)}")
        if supports:
            lines.append(f"supports: {', '.join(supports)}")
        lines.append(f"source: {source.strip() or 'derived in session'}")
        lines.append(f"seen: {', '.join(seen_list)}")
        return "\n".join(lines) + "\n"

    pattern = re.compile(rf"(?ms)^### {re.escape(node_slug)}\r?\n.*?(?=^### |\Z)")
    m = pattern.search(text)
    if m:
        old_block = m.group(0)
        m_seen = re.search(r"^seen:\s*(.+)$", old_block, re.MULTILINE)
        seen_list = [x.strip() for x in m_seen.group(1).split(",") if x.strip()] if m_seen else []
        if session and session not in seen_list:
            seen_list.append(session)
        new_block = _build_block(seen_list or [session])
        updated = text[: m.start()] + new_block + ("\n" if m.end() < len(text) else "") + text[m.end() :]
    else:
        sep = "\n\n" if text.strip() else ""
        updated = text.rstrip() + sep + _build_block([session] if session else [])

    graph_file.write_text(updated, encoding="utf-8")
    return graph_file

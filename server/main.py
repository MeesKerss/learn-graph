"""Learn Graph MCP App Server.

Serves an interactive Knowledge Graph and Mastery Dashboard over MCP Apps
(SEP-1865 + Antigravity aux_pane/global entrypoints) plus structured agent
tools for logging attempts and managing propositions in learn/.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp import types
from mcp.server.mcpserver import MCPServer

from server.parser import parse_workspace
from server.review_sheet import write_review_sheet
from server.scoring import compute_dashboard_state
from server.storage import WorkspaceRegistry, append_ledger_entry, upsert_proposition_entry
from server.web import serve_web

APP_URI = "ui://learn-graph/dashboard.html"

PANE_META: dict[str, Any] = {
    "ui": {"resourceUri": APP_URI},
    "com.google.antigravity/ui": {
        "entrypoints": [
            {"type": "aux_pane", "title": "Learn Graph", "hideFloatingComposer": True},
            {"type": "global", "title": "Learn Graph"},
        ]
    },
}

APP_ONLY_META: dict[str, Any] = {
    "ui": {"visibility": ["app"]},
}


def _default_html_path() -> Path:
    env_override = os.environ.get("LEARN_GRAPH_HTML")
    if env_override:
        return Path(env_override)
    base = Path(__file__).resolve().parent.parent
    candidates = [
        base / "ui" / "dashboard.html",
        base / "ui" / "dist" / "index.html",
        base / "ui" / "dist" / "dashboard.html",
    ]
    for c in candidates:
        if c.is_file():
            return c
    return candidates[0]


def _build_dashboard_payload(
    registry: WorkspaceRegistry, workspace_path: str | None = None
) -> tuple[str, dict[str, Any]]:
    resolved = registry.resolve(workspace_path)
    workspaces = registry.list_workspaces()

    if resolved is None:
        msg = (
            "No learn/ workspace found yet. Register a project folder containing a learn/ "
            "directory from the dashboard, or run learn-graph-setup in a subject folder."
        )
        return msg, {
            "empty": True,
            "error": None if not workspace_path else f"No learn/ directory found under: {workspace_path}",
            "workspaces": workspaces,
        }

    ws = parse_workspace(resolved)
    state = compute_dashboard_state(ws)
    state["empty"] = False
    state["workspaces"] = workspaces

    ov = state["overview"]
    cal_str = f"{ov['calibration_pct']}%" if ov["calibration_pct"] is not None else "N/A"
    summary_lines = [
        f"Learn Graph loaded for: {state['subject']}",
        f"Overall Mastery: {ov['overall_mastery_pct']}% | Calibration: {cal_str} | "
        f"Mapped Nodes: {ov['total_mapped_nodes']} ({ov['mastered_nodes']} mastered, "
        f"{ov['shaky_nodes']} shaky) | Retests Due: {ov['retests_due_count']} | "
        f"Open Misconceptions: {ov['open_misconceptions_count']}",
    ]
    if ov.get("exam_projection"):
        ep = ov["exam_projection"]
        summary_lines.append(
            f"Projected Exam Grade: {ep['estimated_grade']} / {ep['max_grade']} "
            f"(Pass: {ep['pass_grade']})"
        )
    if state.get("suggested_next"):
        summary_lines.append(f"Suggested next: {state['suggested_next']}")
    return "\n".join(summary_lines), state


def create_server(
    data_dir: Path,
    html_path: Path | None = None,
    default_workspace: str | None = None,
) -> MCPServer:
    registry = WorkspaceRegistry(data_dir=data_dir, default_workspace=default_workspace)
    resolved_html_path = html_path

    mcp = MCPServer("learn-graph")

    @mcp.resource(
        APP_URI,
        name="Learn Graph Dashboard",
        title="Learn Graph Dashboard",
        description="Interactive Knowledge Graph, Curriculum Mastery, and Calibration Dashboard",
        mime_type="text/html;profile=mcp-app",
        meta={"ui": {"prefersBorder": False}},
    )
    def dashboard_html() -> str:
        target = resolved_html_path or _default_html_path()
        if not target.is_file():
            return (
                "<!doctype html><html><body style='font-family:system-ui;padding:24px'>"
                "<h2>Learn Graph UI bundle not found</h2>"
                f"<p>Expected single-file HTML at <code>{target}</code>. "
                "Run <code>npm run build</code> in <code>ui/</code>.</p>"
                "</body></html>"
            )
        return target.read_text(encoding="utf-8")

    @mcp.tool(
        name="open_dashboard",
        title="Learn Graph",
        description=(
            "Open or refresh the interactive Learn Graph dashboard in the side pane. "
            "Optionally pass workspace_path to target a specific project folder containing learn/."
        ),
        meta=PANE_META,
    )
    def open_dashboard(workspace_path: str | None = None) -> types.CallToolResult:
        text, payload = _build_dashboard_payload(registry, workspace_path)
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=text)],
            structured_content=payload,
        )

    @mcp.tool(
        name="app_get_dashboard",
        title="Refresh Learn Graph Dashboard",
        description="App-only tool to fetch or refresh dashboard state for a workspace.",
        meta=APP_ONLY_META,
    )
    def app_get_dashboard(workspace_path: str | None = None) -> types.CallToolResult:
        text, payload = _build_dashboard_payload(registry, workspace_path)
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=text)],
            structured_content=payload,
        )

    @mcp.tool(
        name="app_add_workspace",
        title="Register Learning Workspace",
        description="App-only tool to add a project folder containing learn/ to the workspace switcher.",
        meta=APP_ONLY_META,
    )
    def app_add_workspace(workspace_path: str) -> types.CallToolResult:
        cleaned = workspace_path.strip().strip('"').strip("'")
        registered = registry.register(cleaned, make_active=True)
        if registered is None:
            _, current = _build_dashboard_payload(registry, None)
            current["error"] = f"No learn/ directory found inside: {cleaned}"
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=current["error"])],
                structured_content=current,
            )
        text, payload = _build_dashboard_payload(registry, registered)
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=text)],
            structured_content=payload,
        )

    @mcp.tool(
        name="app_generate_review_sheet",
        title="Generate Review Sheet",
        description="App-only tool that compiles learn/ graph and misconceptions into learn/review-sheet.md.",
        meta=APP_ONLY_META,
    )
    def app_generate_review_sheet(workspace_path: str | None = None) -> types.CallToolResult:
        resolved = registry.resolve(workspace_path)
        if resolved is None:
            return types.CallToolResult(
                content=[types.TextContent(type="text", text="No active workspace to export.")],
                structured_content={"ok": False, "error": "No active workspace"},
                is_error=True,
            )
        ws = parse_workspace(resolved)
        state = compute_dashboard_state(ws)
        out_path = write_review_sheet(state)
        payload = {
            "ok": True,
            "file_path": str(out_path),
            "file_uri": out_path.as_uri(),
            "subject": state["subject"],
        }
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=f"Review sheet written to {out_path}")],
            structured_content=payload,
        )

    @mcp.tool(
        name="log_attempt",
        title="Log Learning Attempt",
        description=(
            "Append one validated entry to learn/ledger.jsonl and return updated node and strand mastery %. "
            "Call this after grading a Probe, Predict, Check, Problem, Retest, or Field criterion."
        ),
    )
    def log_attempt(
        session: str,
        node: str,
        kind: str,
        workspace_path: str | None = None,
        verdict: str | None = None,
        confidence: int | None = None,
        level: str | None = None,
        hint_level: int | None = None,
        miss: str | None = None,
        note: str = "",
    ) -> types.CallToolResult:
        resolved = registry.resolve(workspace_path)
        if resolved is None:
            return types.CallToolResult(
                content=[types.TextContent(type="text", text="No learn/ workspace resolved.")],
                is_error=True,
            )
        record = append_ledger_entry(
            workspace_path=resolved,
            session=session,
            node=node,
            kind=kind,
            verdict=verdict,
            confidence=confidence,
            level=level,
            hint_level=hint_level,
            miss=miss,
            note=note,
        )
        ws = parse_workspace(resolved)
        state = compute_dashboard_state(ws)
        node_slug = record["node"]
        node_state = next((n for n in state["nodes"] if n["slug"] == node_slug), None)
        summary = (
            f"Logged {kind} on {node_slug} (verdict={verdict}, level={level}). "
            f"Node mastery: {node_state['effective_score'] if node_state else 'N/A'}% | "
            f"Overall mastery: {state['overview']['overall_mastery_pct']}%"
        )
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=summary)],
            structured_content={
                "record": record,
                "node": node_state,
                "overview": state["overview"],
            },
        )

    @mcp.tool(
        name="upsert_proposition",
        title="Upsert Knowledge Graph Proposition",
        description=(
            "Create or update a proposition entry (### p-<slug>) in learn/graph/<strand>.md "
            "with its prerequisite links (follows/supports), source citation, and session slug."
        ),
    )
    def upsert_proposition(
        strand: str,
        slug: str,
        statement: str,
        source: str,
        session: str,
        workspace_path: str | None = None,
        follows: list[str] | None = None,
        supports: list[str] | None = None,
    ) -> types.CallToolResult:
        resolved = registry.resolve(workspace_path)
        if resolved is None:
            return types.CallToolResult(
                content=[types.TextContent(type="text", text="No learn/ workspace resolved.")],
                is_error=True,
            )
        graph_file = upsert_proposition_entry(
            workspace_path=resolved,
            strand=strand,
            slug=slug,
            statement=statement,
            source=source,
            session=session,
            follows=follows,
            supports=supports,
        )
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=f"Updated {slug} in {graph_file}")],
            structured_content={"file_path": str(graph_file), "strand": strand, "slug": slug},
        )

    @mcp.tool(
        name="get_learning_summary",
        title="Get Learning Progress Summary",
        description="Return compact progress percentages, weakest strands, due retests, and open misconceptions.",
    )
    def get_learning_summary(workspace_path: str | None = None) -> types.CallToolResult:
        text, payload = _build_dashboard_payload(registry, workspace_path)
        if payload.get("empty"):
            return types.CallToolResult(
                content=[types.TextContent(type="text", text=text)],
                structured_content=payload,
            )
        compact = {
            "subject": payload["subject"],
            "overview": payload["overview"],
            "strands": [
                {
                    "slug": s["slug"],
                    "title": s["title"],
                    "mastery_pct": s["mastery_pct"],
                    "rank": s["rank"],
                    "retests_due_count": s["retests_due_count"],
                    "open_misconceptions_count": s["open_misconceptions_count"],
                }
                for s in payload["strands"]
            ],
            "retest_alerts": payload["retest_alerts"],
            "open_misconceptions": payload["open_misconceptions"],
        }
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=text)],
            structured_content=compact,
        )

    return mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Learn Graph MCP App Server")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path.home() / ".gemini" / "learn-graph-data",
        help="Persistent directory for workspace registry",
    )
    parser.add_argument(
        "--html-path",
        type=Path,
        default=None,
        help="Optional path to bundled dashboard HTML file",
    )
    parser.add_argument(
        "--default-workspace",
        type=str,
        default=None,
        help="Optional default workspace path containing learn/",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="Serve the interactive dashboard in a local browser (for Claude Code / Codex CLI)",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Host for --web mode (default: 127.0.0.1)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="Port for --web mode (default: 8765)",
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Do not auto-open the browser in --web mode",
    )
    args = parser.parse_args()

    if args.web:
        registry = WorkspaceRegistry(
            data_dir=args.data_dir,
            default_workspace=args.default_workspace or os.environ.get("LEARN_GRAPH_WORKSPACE"),
        )
        serve_web(
            registry=registry,
            html_path=args.html_path or _default_html_path(),
            host=args.host,
            port=args.port,
            open_browser=not args.no_open,
        )
        return

    server = create_server(
        data_dir=args.data_dir,
        html_path=args.html_path,
        default_workspace=args.default_workspace or os.environ.get("LEARN_GRAPH_WORKSPACE"),
    )
    server.run(transport="stdio")


if __name__ == "__main__":
    main()

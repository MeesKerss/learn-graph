"""Unit tests for learn-graph parser, scoring engine, storage, and MCP tools."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import anyio
import pytest

from server.main import create_server
from server.parser import parse_workspace
from server.review_sheet import render_review_sheet_markdown
from server.scoring import compute_dashboard_state
from server.storage import WorkspaceRegistry, append_ledger_entry, upsert_proposition_entry
from server.web import create_web_server

DEMO_WORKSPACE = Path(__file__).resolve().parent.parent / "examples" / "demo-course"


def test_parse_and_score_demo_workspace() -> None:
    ws = parse_workspace(DEMO_WORKSPACE)
    assert len(ws.strands) == 4
    assert len(ws.nodes) == 9
    assert len(ws.ledger) == 12

    state = compute_dashboard_state(ws, today=date(2026, 12, 17))
    ov = state["overview"]
    assert 0 <= ov["overall_mastery_pct"] <= 100
    assert ov["calibration_pct"] is not None
    assert 0 <= ov["calibration_pct"] <= 100
    assert ov["exam_projection"] is not None
    assert 1.0 <= ov["exam_projection"]["estimated_grade"] <= 10.0
    assert len(state["edges"]) >= 6
    assert len(state["sessions"]) == 2
    assert len(state["open_misconceptions"]) == 1

    md = render_review_sheet_markdown(state)
    assert "# Review Sheet:" in md
    assert "Watch Out For" in md


def test_retention_decay_over_time() -> None:
    ws = parse_workspace(DEMO_WORKSPACE)
    day0 = compute_dashboard_state(ws, today=date(2026, 12, 17))
    day7 = compute_dashboard_state(ws, today=date(2026, 12, 24))
    assert day7["overview"]["overall_mastery_pct"] < day0["overview"]["overall_mastery_pct"]
    assert day7["overview"]["avg_freshness_pct"] < day0["overview"]["avg_freshness_pct"]


def test_storage_and_mcp_server_roundtrip(tmp_path: Path) -> None:
    learn = tmp_path / "demo_subject" / "learn"
    (learn / "graph").mkdir(parents=True)
    (learn / "sessions").mkdir(parents=True)
    (learn / "curriculum.md").write_text(
        "# Curriculum\n\nSubject: Linear Algebra\nStatus: Active\n\n"
        "1. `vectors`: Vector spaces and spans [weight: 5] [target: 2]. Goal: Master spans.\n"
        "2. `eigen`: Eigenvalues [weight: 5] [target: 2]. Goal: Master diagonalization.\n",
        encoding="utf-8",
    )
    (learn / "frontier.md").write_text("# Frontier\n\nRetest queue: empty.\n", encoding="utf-8")
    (learn / "ledger.jsonl").write_text("", encoding="utf-8")

    upsert_proposition_entry(
        workspace_path=tmp_path / "demo_subject",
        strand="vectors",
        slug="p-span-def",
        statement="The span of vectors is the set of all their linear combinations.",
        source="Lecture 1",
        session="2026-12-15-vectors",
    )
    upsert_proposition_entry(
        workspace_path=tmp_path / "demo_subject",
        strand="vectors",
        slug="p-basis-def",
        statement="A basis is a linearly independent spanning set.",
        source="Lecture 1",
        session="2026-12-15-vectors",
        follows=["p-span-def"],
    )
    append_ledger_entry(
        workspace_path=tmp_path / "demo_subject",
        session="2026-12-15-vectors",
        node="p-span-def",
        kind="check",
        verdict="correct",
        confidence=95,
        level="solid",
        note="Clean recall",
    )
    append_ledger_entry(
        workspace_path=tmp_path / "demo_subject",
        session="2026-12-15-vectors",
        node="p-basis-def",
        kind="check",
        verdict="wrong",
        confidence=85,
        level="shaky",
        miss="misconception",
        note="Forgot linear independence",
    )

    server = create_server(
        data_dir=tmp_path / "plugin_data",
        default_workspace=str(tmp_path / "demo_subject"),
    )

    async def _exercise() -> None:
        tools = await server.list_tools()
        tool_names = {t.name for t in tools}
        assert {"open_dashboard", "app_get_dashboard", "log_attempt", "upsert_proposition"} <= tool_names

        res = await server.call_tool("open_dashboard", {})
        assert not res.is_error
        sc = res.structured_content
        assert sc is not None
        assert sc["subject"] == "Linear Algebra"
        assert len(sc["edges"]) == 1
        assert len(sc["open_misconceptions"]) == 1

        # Passing a retest resolves the misconception!
        await server.call_tool(
            "log_attempt",
            {
                "session": "2026-12-16-retest",
                "node": "p-basis-def",
                "kind": "retest",
                "verdict": "correct",
                "confidence": 90,
                "level": "solid",
                "note": "Repaired cleanly",
            },
        )
        res2 = await server.call_tool("app_get_dashboard", {})
        assert len(res2.structured_content["open_misconceptions"]) == 0

    anyio.run(_exercise)


def test_web_server_endpoints_and_file_security(tmp_path: Path) -> None:
    learn = tmp_path / "course" / "learn"
    (learn / "graph").mkdir(parents=True)
    (learn / "sessions").mkdir(parents=True)
    (learn / "curriculum.md").write_text(
        "# Curriculum\n\nSubject: Algorithms\nStatus: Active\n\n1. `dp`: Dynamic programming [target: 2].\n",
        encoding="utf-8",
    )
    (learn / "frontier.md").write_text("# Frontier\n\nRetest queue: empty.\n", encoding="utf-8")
    (learn / "ledger.jsonl").write_text("", encoding="utf-8")
    secret_file = tmp_path / "outside.txt"
    secret_file.write_text("do-not-expose", encoding="utf-8")

    html_file = tmp_path / "dashboard.html"
    html_file.write_text("<html><body><div id='root'></div></body></html>", encoding="utf-8")

    registry = WorkspaceRegistry(tmp_path / "data", default_workspace=str(tmp_path / "course"))
    httpd = create_web_server(registry=registry, html_path=html_file, host="127.0.0.1", port=0)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    try:
        base = f"http://127.0.0.1:{port}"
        with urlopen(f"{base}/") as r:
            assert r.status == 200
            assert b"id='root'" in r.read()

        with urlopen(f"{base}/api/dashboard") as r:
            data = json.loads(r.read().decode("utf-8"))
            assert data["subject"] == "Algorithms"
            assert data["empty"] is False

        req = Request(
            f"{base}/api/review-sheet",
            data=json.dumps({}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urlopen(req) as r:
            rev = json.loads(r.read().decode("utf-8"))
            assert rev["ok"] is True
            assert "# Review Sheet: Algorithms" in rev["content"]

        # Reading a file inside learn/ succeeds
        with urlopen(f"{base}/api/file?path={rev['file_path']}") as r:
            fres = json.loads(r.read().decode("utf-8"))
            assert fres["ok"] is True

        # Reading a file outside learn/ is strictly blocked (403)
        with pytest.raises(HTTPError) as exc_info:
            urlopen(f"{base}/api/file?path={secret_file}")
        assert exc_info.value.code == 403
    finally:
        httpd.shutdown()
        httpd.server_close()

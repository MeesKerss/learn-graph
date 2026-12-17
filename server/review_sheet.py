"""Generates a concise, personalized review sheet from learn/ records."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any


def render_review_sheet_markdown(state: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append(f"# Review Sheet: {state['subject']}")
    lines.append("")
    ov = state["overview"]
    lines.append(
        f"- Generated: {date.today().isoformat()} | Overall Mastery: **{ov['overall_mastery_pct']}%** "
        f"| Calibration: **{ov['calibration_pct'] if ov['calibration_pct'] is not None else 'N/A'}%** "
        f"| Retests Due: **{ov['retests_due_count']}**"
    )
    if ov.get("exam_projection"):
        ep = ov["exam_projection"]
        lines.append(
            f"- Projected Exam Grade: **{ep['estimated_grade']} / {ep['max_grade']}** "
            f"(Pass: {ep['pass_grade']})"
        )
    lines.append("")

    # Section 1: Don't Forget This (Misconceptions + Due Retests)
    lines.append("## 1. Watch Out For (Open Misconceptions & Due Retests)")
    lines.append("")
    if state["open_misconceptions"]:
        for m in state["open_misconceptions"]:
            conf_str = f" ({m['confidence']}% conf)" if m.get("confidence") is not None else ""
            lines.append(f"- **`{m['node']}`**{conf_str}: {m['note']}")
    if state["retest_alerts"]:
        for r in state["retest_alerts"]:
            lines.append(
                f"- **Retest `{r['node']}`** (score {r['effective_score']}%): {r['reason']}"
            )
    if not state["open_misconceptions"] and not state["retest_alerts"]:
        lines.append("- No open misconceptions or overdue retests.")
    lines.append("")

    # Section 2: Strand-by-Strand Propositions
    lines.append("## 2. Knowledge Graph Summary by Strand")
    lines.append("")
    nodes_by_strand: dict[str, list[dict[str, Any]]] = {}
    for n in state["nodes"]:
        nodes_by_strand.setdefault(n["strand"], []).append(n)

    for s in state["strands"]:
        lines.append(f"### {s['title']} (`{s['slug']}`) - {s['mastery_pct']}% ({s['rank']})")
        if s.get("floor"):
            lines.append(f"- **Floor:** {s['floor']}")
        if s.get("ceiling"):
            lines.append(f"- **Ceiling:** {s['ceiling']}")
        s_nodes = nodes_by_strand.get(s["slug"], [])
        if s_nodes:
            lines.append("")
            for n in s_nodes:
                lines.append(
                    f"- **`{n['slug']}`** [{n['status']}, {n['effective_score']}%]: {n['statement']}"
                )
                if n.get("source"):
                    lines.append(f"  - *Source:* {n['source']}")
        else:
            lines.append("- *No propositions recorded yet.*")
        lines.append("")

    # Section 3: Study Feedback Notes
    if state.get("feedback_items"):
        lines.append("## 3. Personal Study Notes")
        lines.append("")
        for item in state["feedback_items"]:
            lines.append(f"- {item}")
        lines.append("")

    return "\n".join(lines)


def write_review_sheet(state: dict[str, Any]) -> Path:
    learn_root = Path(state["learn_root"])
    out_path = learn_root / "review-sheet.md"
    out_path.write_text(render_review_sheet_markdown(state), encoding="utf-8")
    return out_path.resolve()

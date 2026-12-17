"""Parsers for learn-harness / learn-graph workspace files.

Reads curriculum.md, graph/*.md, ledger.jsonl, frontier.md, profile.md,
session-feedback.md, and sessions/*.md cleanly without requiring any database.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class StrandInfo:
    slug: str
    title: str
    description: str = ""
    source: str = ""
    goal: str = ""
    exam_weight: float | None = None
    target_nodes: int | None = None
    order: int = 0
    floor: str = ""
    ceiling: str = ""
    misconceptions: str = ""


@dataclass
class PropositionNode:
    slug: str
    strand: str
    statement: str
    follows: list[str] = field(default_factory=list)
    supports: list[str] = field(default_factory=list)
    source: str = ""
    seen: list[str] = field(default_factory=list)


@dataclass
class LedgerEntry:
    date: str
    session: str
    node: str
    kind: str
    verdict: str | None = None
    confidence: int | None = None
    level: str | None = None
    hint_level: int | None = None
    miss: str | None = None
    note: str = ""
    line_number: int = 0


@dataclass
class RetestItem:
    node: str
    note: str
    due: str | None = None


@dataclass
class SessionSummary:
    slug: str
    title: str
    date: str
    status: str
    goal: str
    question_count: int
    file_path: str
    file_uri: str


@dataclass
class ParsedWorkspace:
    workspace_path: str
    learn_root: str
    subject: str
    curriculum_status: str
    exam_base_grade: float | None
    exam_total_points: float | None
    exam_pass_grade: float | None
    profile_summary: str
    strands: list[StrandInfo]
    nodes: dict[str, PropositionNode]
    ledger: list[LedgerEntry]
    ledger_warnings: int
    retest_queue: list[RetestItem]
    suggested_next: str
    sessions: list[SessionSummary]
    feedback_items: list[str]


def find_learn_root(workspace_path: str | Path) -> Path | None:
    p = Path(workspace_path).expanduser().resolve()
    if p.name == "learn" and p.is_dir():
        return p
    candidate = p / "learn"
    if candidate.is_dir():
        return candidate
    return None


def _slug_to_title(slug: str) -> str:
    return " ".join(w.capitalize() for w in re.split(r"[-_]+", slug) if w)


def _extract_exam_weight(text: str) -> float | None:
    # Explicit [weight: 2.5] tag
    m = re.search(r"\[weight:\s*([0-9]+(?:\.[0-9]+)?)\]", text, re.IGNORECASE)
    if m:
        return float(m.group(1))
    # Range like "2.25-2.50 pts" or "2.0 pts"
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*-\s*([0-9]+(?:\.[0-9]+)?)\s*pts?\b", text, re.IGNORECASE)
    if m:
        return round((float(m.group(1)) + float(m.group(2))) / 2.0, 2)
    m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*pts?\b", text, re.IGNORECASE)
    if m:
        return float(m.group(1))
    return None


def _extract_target_nodes(text: str) -> int | None:
    m = re.search(r"\[target:\s*([0-9]+)\]", text, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return None


def parse_curriculum(path: Path) -> tuple[str, str, float | None, float | None, float | None, list[StrandInfo]]:
    if not path.is_file():
        return ("Untitled Subject", "unknown", None, None, None, [])

    text = path.read_text(encoding="utf-8", errors="replace")
    subject = "Untitled Subject"
    status = "unknown"
    exam_base: float | None = None
    exam_points: float | None = None
    exam_pass: float | None = None
    strands: list[StrandInfo] = []

    m_subj = re.search(r"^Subject:\s*(.+)$", text, re.MULTILINE)
    if m_subj:
        subject = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", m_subj.group(1)).strip()

    m_stat = re.search(r"^Status:\s*(.+)$", text, re.MULTILINE)
    if m_stat:
        status = m_stat.group(1).strip()

    # Parse exam structure like "9 points total + 1 base = 10 (5.5 pass = 4.5/9 points)"
    m_exam = re.search(
        r"([0-9]+(?:\.[0-9]+)?)\s*points?\s*total\s*\+\s*([0-9]+(?:\.[0-9]+)?)\s*base",
        text,
        re.IGNORECASE,
    )
    if m_exam:
        exam_points = float(m_exam.group(1))
        exam_base = float(m_exam.group(2))
    m_pass = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*pass", text, re.IGNORECASE)
    if m_pass:
        exam_pass = float(m_pass.group(1))

    order = 0
    for line in text.splitlines():
        m = re.match(r"^\s*(?:\d+\.|-)\s*`([a-zA-Z0-9_-]+)`\s*:\s*(.+)$", line)
        if not m:
            continue
        order += 1
        slug = m.group(1).strip()
        rest = m.group(2).strip()
        weight = _extract_exam_weight(rest)
        target = _extract_target_nodes(rest)

        source = ""
        goal = ""
        desc = rest

        m_goal = re.search(r"\bGoal:\s*(.+)$", rest)
        if m_goal:
            goal = m_goal.group(1).strip()
            rest_no_goal = rest[: m_goal.start()].strip()
        else:
            rest_no_goal = rest

        m_src = re.search(r"\bSource:\s*(.+)$", rest_no_goal)
        if m_src:
            source = m_src.group(1).strip().rstrip(".")
            desc = rest_no_goal[: m_src.start()].strip().rstrip(".")
        else:
            desc = rest_no_goal.strip().rstrip(".")

        strands.append(
            StrandInfo(
                slug=slug,
                title=_slug_to_title(slug),
                description=desc,
                source=source,
                goal=goal,
                exam_weight=weight,
                target_nodes=target,
                order=order,
            )
        )

    return subject, status, exam_base, exam_points, exam_pass, strands


def parse_graph_dir(graph_dir: Path) -> tuple[dict[str, str], dict[str, PropositionNode]]:
    strand_titles: dict[str, str] = {}
    nodes: dict[str, PropositionNode] = {}
    if not graph_dir.is_dir():
        return strand_titles, nodes

    for md_file in sorted(graph_dir.glob("*.md")):
        strand_slug = md_file.stem
        text = md_file.read_text(encoding="utf-8", errors="replace")
        m_h1 = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        if m_h1:
            strand_titles[strand_slug] = m_h1.group(1).strip()

        sections = re.split(r"^###\s+", text, flags=re.MULTILINE)
        for sec in sections[1:]:
            lines = sec.splitlines()
            if not lines:
                continue
            node_slug = lines[0].strip()
            if not node_slug:
                continue
            statement_lines: list[str] = []
            follows: list[str] = []
            supports: list[str] = []
            source = ""
            seen: list[str] = []

            for ln in lines[1:]:
                stripped = ln.strip()
                if not stripped:
                    continue
                if stripped.startswith("follows:"):
                    val = stripped[len("follows:") :].strip()
                    val = re.sub(r"\(.*?\)", "", val)
                    follows = [x.strip() for x in val.split(",") if x.strip()]
                elif stripped.startswith("supports:"):
                    val = stripped[len("supports:") :].strip()
                    val = re.sub(r"\(.*?\)", "", val)
                    supports = [x.strip() for x in val.split(",") if x.strip()]
                elif stripped.startswith("source:"):
                    source = stripped[len("source:") :].strip()
                elif stripped.startswith("seen:"):
                    val = stripped[len("seen:") :].strip()
                    seen = [x.strip() for x in val.split(",") if x.strip()]
                else:
                    statement_lines.append(stripped)

            nodes[node_slug] = PropositionNode(
                slug=node_slug,
                strand=strand_slug,
                statement=" ".join(statement_lines).strip(),
                follows=follows,
                supports=supports,
                source=source,
                seen=seen,
            )

    return strand_titles, nodes


def parse_ledger(path: Path) -> tuple[list[LedgerEntry], int]:
    entries: list[LedgerEntry] = []
    warnings = 0
    if not path.is_file():
        return entries, warnings

    for idx, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        line = raw.strip()
        if not line:
            continue
        try:
            obj: dict[str, Any] = json.loads(line)
        except json.JSONDecodeError:
            warnings += 1
            continue
        if not isinstance(obj, dict) or not obj.get("node"):
            warnings += 1
            continue
        conf_val = obj.get("confidence")
        conf: int | None = None
        if isinstance(conf_val, (int, float)):
            conf = max(0, min(100, int(round(conf_val))))
        hint_val = obj.get("hint_level")
        hint: int | None = int(hint_val) if isinstance(hint_val, (int, float)) else None

        entries.append(
            LedgerEntry(
                date=str(obj.get("date", "")),
                session=str(obj.get("session", "")),
                node=str(obj.get("node", "")),
                kind=str(obj.get("kind", "observation")),
                verdict=str(obj["verdict"]) if obj.get("verdict") is not None else None,
                confidence=conf,
                level=str(obj["level"]) if obj.get("level") is not None else None,
                hint_level=hint,
                miss=str(obj["miss"]) if obj.get("miss") is not None else None,
                note=str(obj.get("note", "")),
                line_number=idx,
            )
        )
    return entries, warnings


def parse_frontier(path: Path, strands_by_slug: dict[str, StrandInfo]) -> tuple[list[RetestItem], str]:
    retests: list[RetestItem] = []
    suggested_next = ""
    if not path.is_file():
        return retests, suggested_next

    text = path.read_text(encoding="utf-8", errors="replace")
    current_strand: str | None = None
    in_retest = False

    for line in text.splitlines():
        stripped = line.strip()

        # Check section markers
        if stripped.lower().startswith("retest queue:"):
            in_retest = True
            current_strand = None
            continue
        if stripped.lower().startswith("suggested next session:"):
            in_retest = False
            current_strand = None
            suggested_next = stripped.split(":", 1)[1].strip()
            continue
        if stripped.lower().startswith("exam-triage study order"):
            in_retest = False
            current_strand = None
            continue

        # Parse exam weights from triage lines if not yet set on strand
        m_triage = re.match(r"^\d+\.\s*`([a-zA-Z0-9_-]+)`\s*(.+)$", stripped)
        if m_triage and m_triage.group(1) in strands_by_slug:
            s = strands_by_slug[m_triage.group(1)]
            if s.exam_weight is None:
                s.exam_weight = _extract_exam_weight(m_triage.group(2))
            continue

        if in_retest:
            m_rt = re.match(r"^-\s*(.+)$", stripped)
            if m_rt:
                body = m_rt.group(1).strip()
                node_slugs = re.findall(r"`(p-[a-zA-Z0-9_-]+)`", body)
                m_due = re.search(r"due\s+([^:)]+)", body, re.IGNORECASE)
                due = m_due.group(1).strip() if m_due else None
                for ns in node_slugs:
                    retests.append(RetestItem(node=ns, note=body, due=due))
            continue

        m_strand = re.match(r"^-\s*`([a-zA-Z0-9_-]+)`\s*:(.*)$", stripped)
        if m_strand and not line.startswith("  "):
            current_strand = m_strand.group(1)
            continue

        if current_strand and current_strand in strands_by_slug:
            s = strands_by_slug[current_strand]
            if stripped.startswith("- Floor:"):
                s.floor = stripped[len("- Floor:") :].strip()
            elif stripped.startswith("- Ceiling:"):
                s.ceiling = stripped[len("- Ceiling:") :].strip()
            elif stripped.startswith("- Misconceptions:"):
                s.misconceptions = stripped[len("- Misconceptions:") :].strip()

    return retests, suggested_next


def parse_sessions(sessions_dir: Path) -> list[SessionSummary]:
    results: list[SessionSummary] = []
    if not sessions_dir.is_dir():
        return results

    for md_file in sorted(sessions_dir.glob("*.md"), reverse=True):
        text = md_file.read_text(encoding="utf-8", errors="replace")
        m_title = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
        title = m_title.group(1).strip() if m_title else md_file.stem

        m_date = re.search(r"^-\s*Date:\s*(.+)$", text, re.MULTILINE)
        date = m_date.group(1).strip() if m_date else md_file.stem[:10]

        m_slug = re.search(r"^-\s*Slug:\s*(.+)$", text, re.MULTILINE)
        slug = m_slug.group(1).strip() if m_slug else md_file.stem

        m_status = re.search(r"^-\s*Status:\s*(.+)$", text, re.MULTILINE)
        status = m_status.group(1).strip() if m_status else "unknown"

        goal = ""
        m_goal = re.search(r"^##\s+Goal\s*\n+(.+?)(?=\n##|\Z)", text, re.MULTILINE | re.DOTALL)
        if m_goal:
            goal = " ".join(m_goal.group(1).strip().splitlines())

        # Count question rows in ## Questions table
        q_count = 0
        m_q = re.search(r"^##\s+Questions\s*\n+(.+?)(?=\n##|\Z)", text, re.MULTILINE | re.DOTALL)
        if m_q:
            for row in m_q.group(1).splitlines():
                if re.match(r"^\|\s*\d+\s*\|", row.strip()):
                    q_count += 1

        results.append(
            SessionSummary(
                slug=slug,
                title=title,
                date=date,
                status=status,
                goal=goal,
                question_count=q_count,
                file_path=str(md_file.resolve()),
                file_uri=md_file.resolve().as_uri(),
            )
        )
    return results


def parse_profile_summary(path: Path) -> str:
    if not path.is_file():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"^Why this subject:\s*(.+)$", text, re.MULTILINE)
    if m:
        return m.group(1).strip()
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    return lines[0] if lines else ""


def parse_feedback(path: Path) -> list[str]:
    if not path.is_file():
        return []
    items: list[str] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip().startswith("- "):
            items.append(line.strip()[2:].strip())
    return items


def parse_workspace(workspace_path: str | Path) -> ParsedWorkspace:
    learn_root = find_learn_root(workspace_path)
    if learn_root is None:
        raise FileNotFoundError(f"No learn/ directory found under {workspace_path}")

    ws_root = learn_root.parent
    subject, curr_status, exam_base, exam_points, exam_pass, strands = parse_curriculum(
        learn_root / "curriculum.md"
    )
    strand_titles, nodes = parse_graph_dir(learn_root / "graph")

    strands_by_slug = {s.slug: s for s in strands}
    # Merge titles from graph H1s and add any graph-only strands
    for slug, title in strand_titles.items():
        if slug in strands_by_slug:
            strands_by_slug[slug].title = title
        else:
            s = StrandInfo(slug=slug, title=title, order=len(strands) + 1)
            strands.append(s)
            strands_by_slug[slug] = s

    # Also ensure any node whose strand isn't listed yet gets a strand
    for node in nodes.values():
        if node.strand not in strands_by_slug:
            s = StrandInfo(slug=node.strand, title=_slug_to_title(node.strand), order=len(strands) + 1)
            strands.append(s)
            strands_by_slug[node.strand] = s

    ledger, warnings = parse_ledger(learn_root / "ledger.jsonl")
    retests, suggested_next = parse_frontier(learn_root / "frontier.md", strands_by_slug)
    sessions = parse_sessions(learn_root / "sessions")
    profile_summary = parse_profile_summary(learn_root / "profile.md")
    feedback_items = parse_feedback(learn_root / "session-feedback.md")

    return ParsedWorkspace(
        workspace_path=str(ws_root),
        learn_root=str(learn_root),
        subject=subject,
        curriculum_status=curr_status,
        exam_base_grade=exam_base,
        exam_total_points=exam_points,
        exam_pass_grade=exam_pass,
        profile_summary=profile_summary,
        strands=strands,
        nodes=nodes,
        ledger=ledger,
        ledger_warnings=warnings,
        retest_queue=retests,
        suggested_next=suggested_next,
        sessions=sessions,
        feedback_items=feedback_items,
    )

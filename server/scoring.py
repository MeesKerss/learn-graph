"""Deterministic mastery, retention freshness, calibration, and readiness engine.

Computes all dashboard metrics directly from parsed learn/ files so Markdown
and JSONL remain the single source of truth.
"""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, datetime
from typing import Any

from .parser import LedgerEntry, ParsedWorkspace, PropositionNode

LEVEL_ANCHOR: dict[str, int] = {
    "not-yet-engaged": 0,
    "resisted": 15,
    "accepted": 45,
    "shaky": 60,
    "solid": 85,
}

VERDICT_ACCURACY: dict[str, float] = {
    "correct": 1.0,
    "met": 1.0,
    "partial": 0.5,
    "partly": 0.5,
    "wrong": 0.0,
    "missed": 0.0,
    "dontknow": 0.0,
}

DEFAULT_TARGET_NODES_PER_STRAND = 4


def _parse_iso_date(s: str) -> date | None:
    if not s:
        return None
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _strand_rank(score: int, mapped_nodes: int) -> str:
    if mapped_nodes == 0 and score == 0:
        return "Uncharted"
    if score < 20:
        return "Probed"
    if score < 50:
        return "Building"
    if score < 75:
        return "Developing"
    if score < 90:
        return "Exam-Ready"
    return "Mastered"


def compute_dashboard_state(ws: ParsedWorkspace, today: date | None = None) -> dict[str, Any]:
    ref_date = today or date.today()

    # Index ledger entries by node slug
    entries_by_node: dict[str, list[LedgerEntry]] = defaultdict(list)
    for e in ws.ledger:
        entries_by_node[e.node].append(e)

    # Index retest queue by node slug
    retest_by_node: dict[str, list[str]] = defaultdict(list)
    for rt in ws.retest_queue:
        retest_by_node[rt.node].append(rt.note)

    # Build node metrics for every proposition in graph/ (and any ledger-only orphan nodes)
    all_node_slugs = list(ws.nodes.keys())
    for slug in entries_by_node:
        if slug not in ws.nodes:
            all_node_slugs.append(slug)

    node_metrics: dict[str, dict[str, Any]] = {}
    open_misconceptions: list[dict[str, Any]] = []
    retest_alerts: list[dict[str, Any]] = []

    for slug in all_node_slugs:
        prop: PropositionNode | None = ws.nodes.get(slug)
        history = entries_by_node.get(slug, [])

        latest_level: str | None = None
        latest_verdict: str | None = None
        latest_conf: int | None = None
        latest_hint: int | None = None
        latest_date: date | None = None
        last_pass_date: date | None = None
        pass_sessions: set[str] = set()
        pass_dates: set[date] = set()
        had_miss = False
        has_open_misconception = False
        misconception_note = ""
        misconception_conf: int | None = None

        for ev in history:
            ev_date = _parse_iso_date(ev.date)
            if ev_date and (latest_date is None or ev_date >= latest_date):
                latest_date = ev_date
            if ev.level:
                latest_level = ev.level
            if ev.verdict:
                latest_verdict = ev.verdict
            if ev.confidence is not None:
                latest_conf = ev.confidence
            if ev.hint_level is not None:
                latest_hint = ev.hint_level

            is_pass = ev.verdict in {"correct", "met"}
            is_miss = ev.verdict in {"wrong", "missed", "partial", "partly"}

            if is_pass:
                if ev_date and (last_pass_date is None or ev_date >= last_pass_date):
                    last_pass_date = ev_date
                if ev_date:
                    pass_dates.add(ev_date)
                if (ev.hint_level or 0) == 0:
                    pass_sessions.add(f"{ev.session}:{ev.kind}")
                # A clean pass resolves prior misconception on this node
                if ev.kind in {"check", "retest", "problem", "field"} and (ev.hint_level or 0) == 0:
                    has_open_misconception = False
                    misconception_note = ""
                    misconception_conf = None
            elif is_miss:
                had_miss = True
                if ev.miss == "misconception" or (ev.confidence is not None and ev.confidence >= 70):
                    has_open_misconception = True
                    misconception_note = ev.note or "High-confidence miss or misconception"
                    misconception_conf = ev.confidence

        # Base mastery score (0-100)
        if latest_level and latest_level in LEVEL_ANCHOR:
            base_score = float(LEVEL_ANCHOR[latest_level])
        elif latest_verdict and latest_verdict in VERDICT_ACCURACY:
            acc = VERDICT_ACCURACY[latest_verdict]
            base_score = 80.0 if acc == 1.0 else (55.0 if acc == 0.5 else 15.0)
        else:
            # Node exists in graph without ledger attempts yet
            base_score = 45.0 if prop is not None else 0.0

        # Transfer / spaced retest bonus
        extra_passes = max(0, len(pass_sessions) - 1)
        bonus = min(15.0, extra_passes * 5.0)
        if latest_level == "solid" and latest_conf is not None and latest_conf >= 90 and not had_miss:
            bonus = max(bonus, 5.0)
        base_score += bonus

        # Penalties
        if has_open_misconception:
            base_score -= 15.0
        if latest_hint is not None and latest_hint > 0:
            base_score -= 5.0 * latest_hint
        base_score = _clamp(base_score, 0.0, 100.0)

        # Retention freshness factor
        freshness: float | None = None
        stability_days: float | None = None
        days_since_pass: int | None = None
        if last_pass_date is not None:
            k = max(1, len(pass_dates))
            stability_days = 2.0 * (2 ** (k - 1))
            days_since_pass = max(0, (ref_date - last_pass_date).days)
            freshness = max(0.45, math.exp(-days_since_pass / stability_days))

        effective_score = int(round(base_score * (freshness if freshness is not None else 1.0)))
        in_retest_queue = slug in retest_by_node
        needs_refresh = in_retest_queue or (freshness is not None and freshness < 0.75)

        if has_open_misconception:
            status = "misconception"
        elif effective_score >= 80 and latest_level == "solid" and not in_retest_queue:
            status = "mastered"
        elif effective_score >= 40 or latest_level in {"shaky", "accepted"} or (in_retest_queue and effective_score > 0):
            status = "shaky"
        elif len(history) > 0:
            status = "gap"
        else:
            status = "unexplored"

        strand_slug = prop.strand if prop else "unassigned"

        node_obj = {
            "slug": slug,
            "strand": strand_slug,
            "statement": prop.statement if prop else "(Referenced in ledger only)",
            "follows": prop.follows if prop else [],
            "supports": prop.supports if prop else [],
            "source": prop.source if prop else "",
            "seen": prop.seen if prop else [],
            "level": latest_level or "unprobed",
            "status": status,
            "base_score": int(round(base_score)),
            "effective_score": effective_score,
            "freshness_pct": int(round(freshness * 100)) if freshness is not None else None,
            "stability_days": stability_days,
            "days_since_pass": days_since_pass,
            "in_retest_queue": in_retest_queue,
            "needs_refresh": needs_refresh,
            "has_open_misconception": has_open_misconception,
            "misconception_note": misconception_note,
            "attempt_count": len(history),
            "latest_verdict": latest_verdict,
            "latest_confidence": latest_conf,
            "latest_date": latest_date.isoformat() if latest_date else None,
            "history": [
                {
                    "date": ev.date,
                    "session": ev.session,
                    "kind": ev.kind,
                    "verdict": ev.verdict,
                    "confidence": ev.confidence,
                    "level": ev.level,
                    "hint_level": ev.hint_level,
                    "miss": ev.miss,
                    "note": ev.note,
                }
                for ev in history
            ],
        }
        node_metrics[slug] = node_obj

        if has_open_misconception:
            open_misconceptions.append(
                {
                    "node": slug,
                    "strand": strand_slug,
                    "confidence": misconception_conf,
                    "note": misconception_note,
                    "statement": node_obj["statement"],
                }
            )

        if needs_refresh:
            retest_alerts.append(
                {
                    "node": slug,
                    "strand": strand_slug,
                    "effective_score": effective_score,
                    "freshness_pct": node_obj["freshness_pct"],
                    "in_retest_queue": in_retest_queue,
                    "reason": "; ".join(retest_by_node[slug])
                    if in_retest_queue
                    else f"Freshness dropped to {node_obj['freshness_pct']}%",
                }
            )

    # Sort retest alerts: queued first, then lowest effective score
    retest_alerts.sort(key=lambda r: (not r["in_retest_queue"], r["effective_score"]))

    # Compute strand summaries
    strand_summaries: list[dict[str, Any]] = []
    weighted_points_earned = 0.0
    weighted_points_total = 0.0

    for s in sorted(ws.strands, key=lambda x: x.order):
        s_nodes = [n for n in node_metrics.values() if n["strand"] == s.slug]
        target = s.target_nodes or max(len(s_nodes), DEFAULT_TARGET_NODES_PER_STRAND)
        denom = max(len(s_nodes), target, 1)
        mastery_pct = int(round(sum(n["effective_score"] for n in s_nodes) / denom))
        coverage_pct = int(round(min(100.0, (len(s_nodes) / max(target, 1)) * 100.0)))

        counts = {
            "mastered": sum(1 for n in s_nodes if n["status"] == "mastered"),
            "shaky": sum(1 for n in s_nodes if n["status"] == "shaky"),
            "misconception": sum(1 for n in s_nodes if n["status"] == "misconception"),
            "gap": sum(1 for n in s_nodes if n["status"] == "gap"),
            "unexplored": max(0, target - len(s_nodes))
            + sum(1 for n in s_nodes if n["status"] == "unexplored"),
        }

        if s.exam_weight is not None and s.exam_weight > 0:
            weighted_points_total += s.exam_weight
            weighted_points_earned += s.exam_weight * (mastery_pct / 100.0)

        strand_summaries.append(
            {
                "slug": s.slug,
                "title": s.title,
                "description": s.description,
                "source": s.source,
                "goal": s.goal,
                "order": s.order,
                "exam_weight": s.exam_weight,
                "target_nodes": target,
                "mapped_nodes": len(s_nodes),
                "mastery_pct": mastery_pct,
                "coverage_pct": coverage_pct,
                "rank": _strand_rank(mastery_pct, len(s_nodes)),
                "counts": counts,
                "floor": s.floor,
                "ceiling": s.ceiling,
                "misconceptions_text": s.misconceptions,
                "open_misconceptions_count": counts["misconception"],
                "retests_due_count": sum(1 for n in s_nodes if n["needs_refresh"]),
            }
        )

    # Overall subject mastery %
    if strand_summaries:
        if weighted_points_total > 0:
            # Blend weighted strands if all strands have weights, otherwise unweighted average
            all_weighted = all(s["exam_weight"] is not None for s in strand_summaries)
            if all_weighted:
                overall_mastery_pct = int(round((weighted_points_earned / weighted_points_total) * 100.0))
            else:
                overall_mastery_pct = int(
                    round(sum(s["mastery_pct"] for s in strand_summaries) / len(strand_summaries))
                )
        else:
            overall_mastery_pct = int(
                round(sum(s["mastery_pct"] for s in strand_summaries) / len(strand_summaries))
            )
    else:
        overall_mastery_pct = 0

    # Optional projected exam grade (e.g. base 1 + weighted exam points out of 9 = out of 10)
    exam_projection: dict[str, Any] | None = None
    if ws.exam_total_points is not None and strand_summaries:
        base = ws.exam_base_grade or 0.0
        unweighted = [s for s in strand_summaries if s["exam_weight"] is None]
        if not unweighted and weighted_points_total > 0:
            scale = ws.exam_total_points / weighted_points_total
            est_points = round(weighted_points_earned * scale, 2)
        else:
            # Distribute remaining exam points evenly across unweighted strands
            remaining_pts = max(0.0, ws.exam_total_points - weighted_points_total)
            default_w = remaining_pts / max(len(unweighted), 1) if unweighted else 0.0
            earned = weighted_points_earned + sum(
                default_w * (s["mastery_pct"] / 100.0) for s in unweighted
            )
            total_w = weighted_points_total + default_w * len(unweighted)
            scale = (ws.exam_total_points / total_w) if total_w > 0 else 0.0
            est_points = round(earned * scale, 2)
        est_grade = round(base + est_points, 2)
        max_grade = round(base + ws.exam_total_points, 2)
        exam_projection = {
            "estimated_grade": est_grade,
            "max_grade": max_grade,
            "pass_grade": ws.exam_pass_grade,
            "estimated_points": est_points,
            "total_points": ws.exam_total_points,
            "base_grade": base,
        }

    # Calibration (Brier accuracy) & 4 quadrants
    brier_terms: list[float] = []
    quadrants = {
        "well_grounded": 0,  # conf >= 60, acc == 1
        "under_confident": 0,  # conf < 60, acc == 1
        "honest_gap": 0,  # conf < 60, acc < 1
        "overconfident_trap": 0,  # conf >= 60, acc < 1
    }
    bucket_defs = [
        ("0-20%", 0, 20),
        ("21-40%", 21, 40),
        ("41-60%", 41, 60),
        ("61-80%", 61, 80),
        ("81-100%", 81, 100),
    ]
    bucket_acc: dict[str, list[tuple[int, float]]] = {b[0]: [] for b in bucket_defs}

    for ev in ws.ledger:
        if ev.confidence is None or ev.verdict not in VERDICT_ACCURACY:
            continue
        acc = VERDICT_ACCURACY[ev.verdict]
        brier_terms.append(((ev.confidence / 100.0) - acc) ** 2)

        if ev.confidence >= 60 and acc == 1.0:
            quadrants["well_grounded"] += 1
        elif ev.confidence < 60 and acc == 1.0:
            quadrants["under_confident"] += 1
        elif ev.confidence < 60 and acc < 1.0:
            quadrants["honest_gap"] += 1
        else:
            quadrants["overconfident_trap"] += 1

        for label, lo, hi in bucket_defs:
            if lo <= ev.confidence <= hi:
                bucket_acc[label].append((ev.confidence, acc))
                break

    calibration_pct: int | None = None
    if brier_terms:
        calibration_pct = int(round(100.0 * (1.0 - (sum(brier_terms) / len(brier_terms)))))

    calibration_buckets = []
    for label, _, _ in bucket_defs:
        pts = bucket_acc[label]
        if pts:
            avg_conf = int(round(sum(p[0] for p in pts) / len(pts)))
            avg_acc = int(round((sum(p[1] for p in pts) / len(pts)) * 100.0))
        else:
            avg_conf = None
            avg_acc = None
        calibration_buckets.append(
            {
                "label": label,
                "count": len(pts),
                "avg_confidence_pct": avg_conf,
                "actual_accuracy_pct": avg_acc,
            }
        )

    # Retention overview across passed nodes
    freshness_vals = [n["freshness_pct"] for n in node_metrics.values() if n["freshness_pct"] is not None]
    avg_freshness_pct = int(round(sum(freshness_vals) / len(freshness_vals))) if freshness_vals else None

    # Daily activity counts
    activity_by_date: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0})
    for ev in ws.ledger:
        if ev.date:
            d = ev.date[:10]
            activity_by_date[d]["total"] += 1
            if ev.verdict in {"correct", "met"}:
                activity_by_date[d]["correct"] += 1

    activity_series = [
        {"date": d, "total": v["total"], "correct": v["correct"]}
        for d, v in sorted(activity_by_date.items())
    ]

    # Build directed graph edges for interactive Knowledge Graph
    edges: list[dict[str, str]] = []
    seen_edges: set[tuple[str, str, str]] = set()
    for n in node_metrics.values():
        for prem in n["follows"]:
            if prem in node_metrics:
                key = (prem, n["slug"], "follows")
                if key not in seen_edges:
                    seen_edges.add(key)
                    edges.append({"source": prem, "target": n["slug"], "kind": "follows"})
        for tgt in n["supports"]:
            if tgt in node_metrics:
                key = (n["slug"], tgt, "supports")
                if key not in seen_edges:
                    seen_edges.add(key)
                    edges.append({"source": n["slug"], "target": tgt, "kind": "supports"})

    total_mastered = sum(1 for n in node_metrics.values() if n["status"] == "mastered")
    total_shaky = sum(1 for n in node_metrics.values() if n["status"] == "shaky")
    total_mapped = len(node_metrics)

    return {
        "workspace_path": ws.workspace_path,
        "learn_root": ws.learn_root,
        "subject": ws.subject,
        "curriculum_status": ws.curriculum_status,
        "profile_summary": ws.profile_summary,
        "suggested_next": ws.suggested_next,
        "generated_at": ref_date.isoformat(),
        "overview": {
            "overall_mastery_pct": overall_mastery_pct,
            "calibration_pct": calibration_pct,
            "avg_freshness_pct": avg_freshness_pct,
            "total_mapped_nodes": total_mapped,
            "mastered_nodes": total_mastered,
            "shaky_nodes": total_shaky,
            "open_misconceptions_count": len(open_misconceptions),
            "retests_due_count": len(retest_alerts),
            "total_attempts": len(ws.ledger),
            "sessions_count": len(ws.sessions),
            "ledger_warnings": ws.ledger_warnings,
            "exam_projection": exam_projection,
        },
        "strands": strand_summaries,
        "nodes": list(node_metrics.values()),
        "edges": edges,
        "open_misconceptions": open_misconceptions,
        "retest_alerts": retest_alerts,
        "calibration": {
            "score_pct": calibration_pct,
            "sample_count": len(brier_terms),
            "quadrants": quadrants,
            "buckets": calibration_buckets,
        },
        "activity": activity_series,
        "sessions": [
            {
                "slug": sess.slug,
                "title": sess.title,
                "date": sess.date,
                "status": sess.status,
                "goal": sess.goal,
                "question_count": sess.question_count,
                "file_path": sess.file_path,
                "file_uri": sess.file_uri,
            }
            for sess in ws.sessions
        ],
        "feedback_items": ws.feedback_items,
    }

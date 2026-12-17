import React from "react";
import type { DashboardState } from "../types";

interface CalibrationTabProps {
  state: DashboardState;
  canMessage: boolean;
  onSendMessage: (text: string) => void;
}

export const CalibrationTab: React.FC<CalibrationTabProps> = ({
  state,
  canMessage,
  onSendMessage,
}) => {
  const cal = state.calibration!;
  const misconceptions = state.open_misconceptions || [];
  const retests = state.retest_alerts || [];
  const q = cal.quadrants;

  return (
    <div>
      <div className="section-header" style={{ marginTop: 0 }}>
        <h2 className="section-title">
          Confidence Calibration ({cal.score_pct !== null ? `${cal.score_pct}%` : "N/A"})
        </h2>
        <span className="muted" style={{ fontSize: 12 }}>
          Based on {cal.sample_count} graded responses with confidence %
        </span>
      </div>

      <div className="quad-grid" style={{ marginBottom: 14 }}>
        <div className="card">
          <div className="kpi-label">Well-Grounded</div>
          <div className="kpi-value" style={{ color: "var(--color-text-success, #22c55e)" }}>
            {q.well_grounded}
          </div>
          <div className="kpi-sub">Right + confident (&gt;=60%)</div>
        </div>
        <div className="card">
          <div className="kpi-label">Honest Gaps</div>
          <div className="kpi-value" style={{ color: "var(--color-text-info, #3b82f6)" }}>
            {q.honest_gap}
          </div>
          <div className="kpi-sub">Missed/DK + unsure (&lt;60%)</div>
        </div>
        <div className="card">
          <div className="kpi-label">Under-Confident</div>
          <div className="kpi-value" style={{ color: "var(--color-text-warning, #f59e0b)" }}>
            {q.under_confident}
          </div>
          <div className="kpi-sub">Right + unsure (&lt;60%)</div>
        </div>
        <div className="card">
          <div className="kpi-label">Overconfident Traps</div>
          <div className="kpi-value" style={{ color: "var(--color-text-danger, #ef4444)" }}>
            {q.overconfident_trap}
          </div>
          <div className="kpi-sub">Missed + confident (&gt;=60%)</div>
        </div>
      </div>

      {/* Confidence Bucket Bar Chart */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
          <strong style={{ fontSize: 12.5 }}>Predicted Confidence vs Actual Accuracy</strong>
          <div className="graph-legend">
            <span className="legend-item">
              <span className="legend-dot" style={{ background: "var(--color-text-info, #3b82f6)" }} /> Avg Confidence
            </span>
            <span className="legend-item">
              <span className="legend-dot seg-mastered" /> Actual Accuracy
            </span>
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
          {cal.buckets.map((b) => (
            <div key={b.label} style={{ display: "grid", gridTemplateColumns: "64px 1fr 48px", gap: 8, alignItems: "center" }}>
              <span className="mono" style={{ fontSize: 11.5 }}>{b.label}</span>
              <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
                <div className="progress-track" style={{ height: 6 }}>
                  <div
                    className="progress-seg"
                    style={{
                      width: `${b.avg_confidence_pct ?? 0}%`,
                      background: "var(--color-text-info, #3b82f6)",
                    }}
                  />
                </div>
                <div className="progress-track" style={{ height: 6 }}>
                  <div
                    className="progress-seg seg-mastered"
                    style={{ width: `${b.actual_accuracy_pct ?? 0}%` }}
                  />
                </div>
              </div>
              <span className="muted" style={{ fontSize: 11.5, textAlign: "right" }}>
                n={b.count}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Open Misconceptions */}
      <div className="section-header">
        <h2 className="section-title">Open Misconceptions ({misconceptions.length})</h2>
      </div>
      {misconceptions.length === 0 ? (
        <div className="card muted" style={{ marginBottom: 16 }}>
          No open misconceptions detected in the ledger.
        </div>
      ) : (
        <div className="list-stack" style={{ marginBottom: 16 }}>
          {misconceptions.map((m) => (
            <div key={m.node} className="list-row">
              <div style={{ flex: "1 1 220px", minWidth: 0 }}>
                <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
                  <span className="mono" style={{ fontWeight: 600 }}>{m.node}</span>
                  <span className="pill">{m.strand}</span>
                  {m.confidence !== null && (
                    <span className="pill danger">{m.confidence}% conf miss</span>
                  )}
                </div>
                <div style={{ marginTop: 4 }}>{m.note}</div>
              </div>
              {canMessage && (
                <button
                  className="btn btn-primary btn-sm"
                  onClick={() => onSendMessage(`practice ${m.node}`)}
                >
                  Repair Now
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Retest Queue & Retention Watchlist */}
      <div className="section-header">
        <h2 className="section-title">Retest Queue & Retention Watchlist ({retests.length})</h2>
        {canMessage && retests.length > 0 && (
          <button
            className="btn btn-primary btn-sm"
            onClick={() => onSendMessage("practice")}
          >
            Run Retest Session
          </button>
        )}
      </div>
      {retests.length === 0 ? (
        <div className="card muted">All mastered nodes are fresh and no retests are due.</div>
      ) : (
        <div className="list-stack">
          {retests.map((r) => (
            <div key={r.node} className="list-row">
              <div style={{ flex: "1 1 220px", minWidth: 0 }}>
                <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
                  <span className="mono" style={{ fontWeight: 600 }}>{r.node}</span>
                  <span className="pill">{r.strand}</span>
                  <span className="pill warning">{r.effective_score}% score</span>
                  {r.freshness_pct !== null && (
                    <span className="pill">Freshness {r.freshness_pct}%</span>
                  )}
                </div>
                <div className="muted" style={{ marginTop: 4, fontSize: 12 }}>{r.reason}</div>
              </div>
              {canMessage && (
                <button
                  className="btn btn-sm"
                  onClick={() => onSendMessage(`practice ${r.node}`)}
                >
                  Retest
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

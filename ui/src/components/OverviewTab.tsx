import React from "react";
import type { DashboardState, StrandSummary } from "../types";

interface OverviewTabProps {
  state: DashboardState;
  canMessage: boolean;
  onSendMessage: (text: string) => void;
  onFocusStrandInGraph: (strandSlug: string) => void;
  onGenerateReview: () => void;
  busyReview: boolean;
}

function RadialGauge({ pct, color }: { pct: number; color: string }) {
  const radius = 21;
  const circ = 2 * Math.PI * radius;
  const clamped = Math.max(0, Math.min(100, pct));
  const offset = circ - (clamped / 100) * circ;
  return (
    <svg width="52" height="52" viewBox="0 0 52 52" aria-hidden="true">
      <circle
        cx="26"
        cy="26"
        r={radius}
        fill="none"
        stroke="var(--color-border-primary, rgba(148,163,184,0.22))"
        strokeWidth="5"
      />
      <circle
        cx="26"
        cy="26"
        r={radius}
        fill="none"
        stroke={color}
        strokeWidth="5"
        strokeLinecap="round"
        strokeDasharray={circ}
        strokeDashoffset={offset}
        transform="rotate(-90 26 26)"
      />
      <text
        x="26"
        y="30"
        textAnchor="middle"
        fontSize="11.5"
        fontWeight="700"
        fill="var(--color-text-primary, #e6e8ef)"
      >
        {clamped}%
      </text>
    </svg>
  );
}

function rankClass(rank: string): string {
  if (rank === "Mastered" || rank === "Exam-Ready") return "pill success";
  if (rank === "Developing" || rank === "Building") return "pill warning";
  return "pill";
}

function truncate(text: string, maxLen: number): string {
  if (!text || text.length <= maxLen) return text;
  return text.slice(0, maxLen - 1).trimEnd() + "...";
}

export const OverviewTab: React.FC<OverviewTabProps> = ({
  state,
  canMessage,
  onSendMessage,
  onFocusStrandInGraph,
  onGenerateReview,
  busyReview,
}) => {
  const ov = state.overview!;
  const strands = state.strands || [];
  const ep = ov.exam_projection;

  const weakestStrand: StrandSummary | undefined = [...strands].sort(
    (a, b) => a.mastery_pct - b.mastery_pct
  )[0];

  return (
    <div>
      {state.suggested_next && (
        <div className="banner info">
          <div style={{ flex: "1 1 240px", minWidth: 0 }}>
            <strong>Suggested next:</strong> {state.suggested_next}
          </div>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            {canMessage && weakestStrand && (
              <button
                className="btn btn-primary btn-sm"
                onClick={() => onSendMessage(`learn ${weakestStrand.slug}`)}
              >
                Learn {weakestStrand.slug}
              </button>
            )}
            {canMessage && ov.retests_due_count > 0 && (
              <button
                className="btn btn-sm"
                onClick={() => onSendMessage("practice")}
              >
                Run Retests ({ov.retests_due_count})
              </button>
            )}
            <button
              className="btn btn-sm"
              disabled={busyReview}
              onClick={onGenerateReview}
            >
              {busyReview ? "Generating..." : "Review Sheet"}
            </button>
          </div>
        </div>
      )}

      <div className="kpi-grid">
        <div className="card kpi-card">
          <div>
            <div className="kpi-label">Overall Mastery</div>
            <div className="kpi-value">{ov.overall_mastery_pct}%</div>
            <div className="kpi-sub">
              {ov.mastered_nodes}/{ov.total_mapped_nodes} mapped solid
            </div>
          </div>
          <RadialGauge
            pct={ov.overall_mastery_pct}
            color="var(--color-text-success, #22c55e)"
          />
        </div>

        {ep ? (
          <div className="card kpi-card">
            <div>
              <div className="kpi-label">Projected Exam Grade</div>
              <div className="kpi-value">
                {ep.estimated_grade.toFixed(1)}
                <span style={{ fontSize: 13, fontWeight: 500 }} className="muted">
                  {" "}
                  / {ep.max_grade}
                </span>
              </div>
              <div className="kpi-sub">
                {ep.pass_grade !== null
                  ? ep.estimated_grade >= ep.pass_grade
                    ? `Above ${ep.pass_grade} pass line`
                    : `Pass line: ${ep.pass_grade}`
                  : `${ep.estimated_points}/${ep.total_points} pts`}
              </div>
            </div>
            <RadialGauge
              pct={Math.round((ep.estimated_grade / ep.max_grade) * 100)}
              color={
                ep.pass_grade !== null && ep.estimated_grade >= ep.pass_grade
                  ? "var(--color-text-success, #22c55e)"
                  : "var(--color-text-warning, #f59e0b)"
              }
            />
          </div>
        ) : (
          <div className="card kpi-card">
            <div>
              <div className="kpi-label">Total Attempts</div>
              <div className="kpi-value">{ov.total_attempts}</div>
              <div className="kpi-sub">Across {ov.sessions_count} sessions</div>
            </div>
          </div>
        )}

        <div className="card kpi-card">
          <div>
            <div className="kpi-label">Calibration Score</div>
            <div className="kpi-value">
              {ov.calibration_pct !== null ? `${ov.calibration_pct}%` : "N/A"}
            </div>
            <div className="kpi-sub">Confidence vs accuracy</div>
          </div>
          {ov.calibration_pct !== null && (
            <RadialGauge
              pct={ov.calibration_pct}
              color="var(--color-text-info, #3b82f6)"
            />
          )}
        </div>

        <div className="card kpi-card">
          <div>
            <div className="kpi-label">Retention & Alerts</div>
            <div className="kpi-value">
              {ov.avg_freshness_pct !== null ? `${ov.avg_freshness_pct}%` : "N/A"}
            </div>
            <div className="kpi-sub">
              {ov.retests_due_count} retests due, {ov.open_misconceptions_count} traps
            </div>
          </div>
          {ov.avg_freshness_pct !== null && (
            <RadialGauge
              pct={ov.avg_freshness_pct}
              color={
                ov.retests_due_count > 0
                  ? "var(--color-text-warning, #f59e0b)"
                  : "var(--color-text-success, #22c55e)"
              }
            />
          )}
        </div>
      </div>

      <div className="section-header">
        <h2 className="section-title">Curriculum Strands ({strands.length})</h2>
        <div className="graph-legend">
          <span className="legend-item">
            <span className="legend-dot seg-mastered" /> Mastered
          </span>
          <span className="legend-item">
            <span className="legend-dot seg-shaky" /> Shaky
          </span>
          <span className="legend-item">
            <span className="legend-dot seg-misconception" /> Misconception
          </span>
          <span className="legend-item">
            <span className="legend-dot" style={{ background: "var(--color-border-primary, rgba(148,163,184,0.35))" }} /> Unexplored
          </span>
        </div>
      </div>

      <div className="strand-grid">
        {strands.map((s) => {
          const totalSlots = Math.max(
            s.counts.mastered +
              s.counts.shaky +
              s.counts.misconception +
              s.counts.gap +
              s.counts.unexplored,
            1
          );
          const pctM = (s.counts.mastered / totalSlots) * 100;
          const pctS = (s.counts.shaky / totalSlots) * 100;
          const pctX = (s.counts.misconception / totalSlots) * 100;
          const pctG = (s.counts.gap / totalSlots) * 100;

          return (
            <div key={s.slug} className="card strand-card">
              <div className="strand-top">
                <div style={{ minWidth: 0 }}>
                  <div className="strand-title">{s.title}</div>
                  <div className="strand-slug">
                    {s.slug}
                    {s.exam_weight !== null ? ` · ${s.exam_weight} pts` : ""}
                  </div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <span style={{ fontWeight: 700, fontSize: 15 }}>
                    {s.mastery_pct}%
                  </span>
                  <span className={rankClass(s.rank)}>{s.rank}</span>
                </div>
              </div>

              <div className="progress-track" title={`${s.mastery_pct}% mastery`}>
                <div className="progress-seg seg-mastered" style={{ width: `${pctM}%` }} />
                <div className="progress-seg seg-shaky" style={{ width: `${pctS}%` }} />
                <div className="progress-seg seg-misconception" style={{ width: `${pctX}%` }} />
                <div className="progress-seg seg-gap" style={{ width: `${pctG}%` }} />
              </div>

              <div style={{ display: "flex", flexWrap: "wrap", gap: 5 }}>
                <span className="pill">
                  {s.mapped_nodes}/{s.target_nodes} nodes
                </span>
                {s.open_misconceptions_count > 0 && (
                  <span className="pill danger">
                    {s.open_misconceptions_count} misconception
                    {s.open_misconceptions_count > 1 ? "s" : ""}
                  </span>
                )}
                {s.retests_due_count > 0 && (
                  <span className="pill warning">
                    {s.retests_due_count} retest due
                  </span>
                )}
              </div>

              {(s.floor || s.ceiling) && (
                <div className="strand-meta">
                  {s.floor && (
                    <div>
                      <strong>Floor:</strong> {truncate(s.floor, 110)}
                    </div>
                  )}
                  {s.ceiling && (
                    <div>
                      <strong>Ceiling:</strong> {truncate(s.ceiling, 110)}
                    </div>
                  )}
                </div>
              )}

              <div className="strand-actions">
                <button
                  className="btn btn-sm"
                  onClick={() => onFocusStrandInGraph(s.slug)}
                >
                  Graph
                </button>
                {canMessage && (
                  <>
                    <button
                      className="btn btn-primary btn-sm"
                      onClick={() => onSendMessage(`learn ${s.slug}`)}
                    >
                      Learn
                    </button>
                    <button
                      className="btn btn-sm"
                      onClick={() => onSendMessage(`practice ${s.slug}`)}
                    >
                      Practice
                    </button>
                  </>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

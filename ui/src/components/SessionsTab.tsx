import React from "react";
import type { DashboardState } from "../types";

interface SessionsTabProps {
  state: DashboardState;
  onOpenFile: (fileUri: string, filePath?: string) => void;
  onGenerateReview: () => void;
  busyReview: boolean;
  reviewNotice: string | null;
}

export const SessionsTab: React.FC<SessionsTabProps> = ({
  state,
  onOpenFile,
  onGenerateReview,
  busyReview,
  reviewNotice,
}) => {
  const sessions = state.sessions || [];
  const activity = state.activity || [];
  const maxAttempts = Math.max(...activity.map((a) => a.total), 1);

  return (
    <div>
      {/* Review Sheet Generator */}
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", gap: 10, alignItems: "center" }}>
          <div style={{ flex: "1 1 240px" }}>
            <div style={{ fontWeight: 600, fontSize: 13.5 }}>Personalized Review Sheet</div>
            <div className="muted" style={{ fontSize: 12, marginTop: 2 }}>
              Compiles all mapped propositions, open misconceptions, due retests, and study notes into{" "}
              <span className="mono">learn/review-sheet.md</span>.
            </div>
          </div>
          <button
            className="btn btn-primary"
            disabled={busyReview}
            onClick={onGenerateReview}
          >
            {busyReview ? "Generating..." : "Generate & Open Sheet"}
          </button>
        </div>
        {reviewNotice && (
          <div className="muted" style={{ marginTop: 8, fontSize: 12 }}>
            {reviewNotice}
          </div>
        )}
      </div>

      {/* Daily Activity */}
      {activity.length > 0 && (
        <div className="card" style={{ marginBottom: 16 }}>
          <div style={{ fontWeight: 600, fontSize: 12.5, marginBottom: 10 }}>
            Daily Graded Attempts
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 7 }}>
            {activity.map((pt) => {
              const totalW = (pt.total / maxAttempts) * 100;
              const passW = pt.total > 0 ? (pt.correct / pt.total) * 100 : 0;
              return (
                <div
                  key={pt.date}
                  style={{ display: "grid", gridTemplateColumns: "82px 1fr 96px", gap: 8, alignItems: "center" }}
                >
                  <span className="mono" style={{ fontSize: 11.5 }}>{pt.date}</span>
                  <div className="progress-track" style={{ height: 10 }}>
                    <div
                      className="progress-seg"
                      style={{
                        width: `${totalW}%`,
                        background: "var(--color-background-info, rgba(59,130,246,0.35))",
                        position: "relative",
                      }}
                    >
                      <div
                        className="progress-seg seg-mastered"
                        style={{ width: `${passW}%` }}
                      />
                    </div>
                  </div>
                  <span className="muted" style={{ fontSize: 11.5, textAlign: "right" }}>
                    {pt.correct}/{pt.total} correct
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Session History */}
      <div className="section-header">
        <h2 className="section-title">Session Logs ({sessions.length})</h2>
      </div>
      {sessions.length === 0 ? (
        <div className="card muted">No session logs found in learn/sessions/.</div>
      ) : (
        <div className="list-stack">
          {sessions.map((sess) => (
            <div key={sess.slug} className="list-row">
              <div style={{ flex: "1 1 240px", minWidth: 0 }}>
                <div style={{ display: "flex", gap: 6, alignItems: "center", flexWrap: "wrap" }}>
                  <strong style={{ fontSize: 13 }}>{sess.title}</strong>
                  <span
                    className={`pill ${
                      sess.status === "closed"
                        ? "success"
                        : sess.status === "in progress"
                        ? "info"
                        : ""
                    }`}
                  >
                    {sess.status}
                  </span>
                  <span className="pill">{sess.question_count} Qs</span>
                </div>
                <div className="muted" style={{ fontSize: 11.5, marginTop: 3 }}>
                  {sess.date} · <span className="mono">{sess.slug}</span>
                </div>
                {sess.goal && (
                  <div style={{ fontSize: 12, marginTop: 4 }}>{sess.goal}</div>
                )}
              </div>
              <button
                className="btn btn-sm"
                onClick={() => onOpenFile(sess.file_uri, sess.file_path)}
              >
                Open Log
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

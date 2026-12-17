import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  App as McpApp,
  applyDocumentTheme,
  applyHostStyleVariables,
} from "@modelcontextprotocol/ext-apps";
import { z } from "zod";
import { OverviewTab } from "./components/OverviewTab";
import { KnowledgeGraphView } from "./components/KnowledgeGraphView";
import { CalibrationTab } from "./components/CalibrationTab";
import { SessionsTab } from "./components/SessionsTab";
import type { DashboardState } from "./types";

type TabId = "overview" | "graph" | "calibration" | "sessions";

const TogglePaneResult = z.object({ isError: z.boolean().optional() }).passthrough();

function detectWebMode(): boolean {
  try {
    return window.self === window.top && window.location.protocol.startsWith("http");
  } catch {
    return false;
  }
}

function shortSubject(raw?: string): string {
  if (!raw) return "Learn Graph";
  const idx = raw.indexOf(", per ");
  return idx > 0 ? raw.slice(0, idx) : raw;
}

function getInitialTab(): TabId {
  try {
    const t = new URLSearchParams(window.location.search).get("tab");
    if (t === "overview" || t === "graph" || t === "calibration" || t === "sessions") {
      return t;
    }
  } catch {
    // ignore
  }
  return "overview";
}

function getInitialNode(): string | null {
  try {
    return new URLSearchParams(window.location.search).get("node");
  } catch {
    return null;
  }
}

export const App: React.FC = () => {
  const isWebMode = detectWebMode();
  const appRef = useRef<McpApp | null>(null);
  const [connected, setConnected] = useState(isWebMode);
  const [canMessage, setCanMessage] = useState(isWebMode);
  const [state, setState] = useState<DashboardState | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<TabId>(getInitialTab);
  const [graphStrandFilter, setGraphStrandFilter] = useState<string | null>(null);
  const initialSelectedNode = getInitialNode();
  const [showAddWs, setShowAddWs] = useState(false);
  const [newWsPath, setNewWsPath] = useState("");
  const [busyReview, setBusyReview] = useState(false);
  const [reviewNotice, setReviewNotice] = useState<string | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [autoPoll, setAutoPoll] = useState(true);
  const [toast, setToast] = useState<string | null>(null);
  const [fileModal, setFileModal] = useState<{ title: string; content: string } | null>(null);

  const showToast = useCallback((msg: string) => {
    setToast(msg);
    window.setTimeout(() => {
      setToast((cur) => (cur === msg ? null : cur));
    }, 2800);
  }, []);

  const applyDashboard = useCallback((sc: DashboardState | undefined) => {
    if (sc && typeof sc === "object") {
      setState(sc);
      setStatusError(sc.error || null);
      setLoading(false);
    }
  }, []);

  const fetchWebDashboard = useCallback(
    async (workspacePath?: string, silent = false) => {
      if (!silent) setLoading(true);
      try {
        const qs = workspacePath ? `?workspace_path=${encodeURIComponent(workspacePath)}` : "";
        const resp = await fetch(`/api/dashboard${qs}`);
        const data = (await resp.json()) as DashboardState;
        applyDashboard(data);
      } catch (err) {
        if (!silent) {
          setStatusError(`Could not reach local server: ${String(err)}`);
          setLoading(false);
        }
      }
    },
    [applyDashboard]
  );

  // Initialize either Web HTTP mode or MCP App iframe bridge
  useEffect(() => {
    if (isWebMode) {
      fetchWebDashboard(undefined, false);
      return;
    }

    const app = new McpApp({ name: "Learn Graph", version: "0.2.0" }, {});
    appRef.current = app;

    // Register handlers BEFORE connect() so no initial notification is missed
    app.ontoolinput = () => {
      setLoading(true);
    };
    app.ontoolresult = (result) => {
      applyDashboard(result?.structuredContent as DashboardState | undefined);
    };
    app.onhostcontextchanged = (ctx) => {
      if (ctx.theme) applyDocumentTheme(ctx.theme);
      if (ctx.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
    };

    app
      .connect()
      .then(() => {
        setConnected(true);
        const ctx = app.getHostContext();
        if (ctx?.theme) applyDocumentTheme(ctx.theme);
        if (ctx?.styles?.variables) applyHostStyleVariables(ctx.styles.variables);
        const caps = app.getHostCapabilities();
        setCanMessage(Boolean(caps?.message));
      })
      .catch((err) => {
        setStatusError(`MCP host connection unavailable: ${String(err)}`);
        setLoading(false);
      });
  }, [isWebMode, fetchWebDashboard, applyDashboard]);

  // Live polling in standalone --web mode so terminal updates from Claude Code / Codex appear automatically
  useEffect(() => {
    if (!isWebMode || !autoPoll) return;
    const id = window.setInterval(() => {
      fetchWebDashboard(state?.workspace_path, true);
    }, 4000);
    return () => window.clearInterval(id);
  }, [isWebMode, autoPoll, state?.workspace_path, fetchWebDashboard]);

  const callRefresh = useCallback(
    async (workspacePath?: string) => {
      if (isWebMode) {
        await fetchWebDashboard(workspacePath, false);
        return;
      }
      const app = appRef.current;
      if (!app || !connected) return;
      setLoading(true);
      setStatusError(null);
      try {
        const res = await app.callServerTool({
          name: "app_get_dashboard",
          arguments: workspacePath ? { workspace_path: workspacePath } : {},
        });
        applyDashboard(res?.structuredContent as DashboardState | undefined);
      } catch (err) {
        setStatusError(String(err));
        setLoading(false);
      }
    },
    [isWebMode, fetchWebDashboard, connected, applyDashboard]
  );

  const handleAddWorkspace = useCallback(async () => {
    if (!newWsPath.trim()) return;
    if (isWebMode) {
      setLoading(true);
      setStatusError(null);
      try {
        const resp = await fetch("/api/workspaces", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ workspace_path: newWsPath.trim() }),
        });
        const data = (await resp.json()) as DashboardState;
        applyDashboard(data);
        setNewWsPath("");
        setShowAddWs(false);
      } catch (err) {
        setStatusError(String(err));
        setLoading(false);
      }
      return;
    }

    const app = appRef.current;
    if (!app || !connected) return;
    setLoading(true);
    setStatusError(null);
    try {
      const res = await app.callServerTool({
        name: "app_add_workspace",
        arguments: { workspace_path: newWsPath.trim() },
      });
      applyDashboard(res?.structuredContent as DashboardState | undefined);
      setNewWsPath("");
      setShowAddWs(false);
    } catch (err) {
      setStatusError(String(err));
      setLoading(false);
    }
  }, [isWebMode, connected, newWsPath, applyDashboard]);

  const handleSendMessage = useCallback(
    async (text: string) => {
      if (isWebMode) {
        try {
          await navigator.clipboard.writeText(text);
          showToast(`Copied "${text}" to clipboard (paste in Claude Code / Codex)`);
        } catch {
          showToast(`Run in your terminal harness: ${text}`);
        }
        return;
      }
      const app = appRef.current;
      if (!app || !canMessage) return;
      try {
        await app.sendMessage({
          role: "user",
          content: [{ type: "text", text }],
        });
      } catch (err) {
        setStatusError(`Could not send message: ${String(err)}`);
      }
    },
    [isWebMode, canMessage, showToast]
  );

  const handleOpenFile = useCallback(
    async (fileUri: string, filePath?: string) => {
      if (isWebMode && filePath) {
        try {
          const resp = await fetch(`/api/file?path=${encodeURIComponent(filePath)}`);
          const data = (await resp.json()) as { ok?: boolean; name?: string; content?: string; error?: string };
          if (data.ok && data.content !== undefined) {
            setFileModal({ title: data.name || filePath, content: data.content });
          } else {
            showToast(data.error || "Could not open file");
          }
        } catch (err) {
          showToast(`Could not load file: ${String(err)}`);
        }
        return;
      }
      const app = appRef.current;
      if (!app) return;
      try {
        const res = await app.request(
          {
            method: "com.google.antigravity/toggle-aux-pane",
            params: { tabType: "fileView", uri: fileUri },
          } as never,
          TogglePaneResult
        );
        if (res?.isError) {
          setReviewNotice(`Saved at ${fileUri} (open directly from your workspace)`);
        }
      } catch {
        setReviewNotice(`Saved at ${fileUri} (file preview not supported on this surface)`);
      }
    },
    [isWebMode, showToast]
  );

  const handleGenerateReview = useCallback(async () => {
    setBusyReview(true);
    setReviewNotice(null);
    try {
      if (isWebMode) {
        const resp = await fetch("/api/review-sheet", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(
            state?.workspace_path ? { workspace_path: state.workspace_path } : {}
          ),
        });
        const data = (await resp.json()) as {
          ok?: boolean;
          file_path?: string;
          name?: string;
          content?: string;
          error?: string;
        };
        if (data.ok && data.content !== undefined) {
          setReviewNotice(`Generated ${data.file_path}`);
          setFileModal({ title: data.name || "review-sheet.md", content: data.content });
        } else {
          setReviewNotice(data.error || "Could not generate review sheet.");
        }
        return;
      }

      const app = appRef.current;
      if (!app || !connected) return;
      const res = await app.callServerTool({
        name: "app_generate_review_sheet",
        arguments: state?.workspace_path ? { workspace_path: state.workspace_path } : {},
      });
      const sc = res?.structuredContent as { ok?: boolean; file_path?: string; file_uri?: string } | undefined;
      if (sc?.ok && sc.file_uri) {
        setReviewNotice(`Generated ${sc.file_path}`);
        await handleOpenFile(sc.file_uri, sc.file_path);
      } else {
        setReviewNotice("Could not generate review sheet.");
      }
    } catch (err) {
      setReviewNotice(`Error: ${String(err)}`);
    } finally {
      setBusyReview(false);
    }
  }, [isWebMode, connected, state?.workspace_path, handleOpenFile]);

  const workspaces = state?.workspaces || [];
  const ov = state?.overview;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-block">
          <h1 className="brand-title">
            {state && !state.empty ? shortSubject(state.subject) : "Learn Graph"}
          </h1>
          <p className="brand-subtitle">
            {state && !state.empty
              ? state.profile_summary || state.workspace_path
              : "Curriculum Mastery & Knowledge Graph Dashboard"}
          </p>
        </div>

        <div className="topbar-controls">
          {isWebMode && (
            <button
              className={`btn btn-sm ${autoPoll ? "btn-primary" : ""}`}
              title="Toggle 4-second live polling for terminal harnesses"
              onClick={() => setAutoPoll((v) => !v)}
            >
              {autoPoll ? "Live" : "Paused"}
            </button>
          )}
          {workspaces.length > 0 && (
            <select
              className="select"
              aria-label="Select learning workspace"
              value={state?.workspace_path || ""}
              onChange={(e) => callRefresh(e.target.value)}
            >
              {workspaces.map((w) => (
                <option key={w.path} value={w.path}>
                  {w.name}
                </option>
              ))}
            </select>
          )}
          <button className="btn btn-sm" onClick={() => setShowAddWs((v) => !v)}>
            + Folder
          </button>
          <button
            className="btn btn-sm"
            disabled={!connected || loading}
            onClick={() => callRefresh(state?.workspace_path)}
          >
            {loading ? "..." : "Refresh"}
          </button>
        </div>
      </header>

      {showAddWs && (
        <div className="add-ws-bar">
          <input
            className="input"
            type="text"
            placeholder="Path to project folder containing learn/ (e.g. C:\Users\...\my_course)"
            value={newWsPath}
            onChange={(e) => setNewWsPath(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") handleAddWorkspace();
            }}
          />
          <button className="btn btn-primary btn-sm" onClick={handleAddWorkspace}>
            Connect
          </button>
          <button className="btn btn-sm" onClick={() => setShowAddWs(false)}>
            Cancel
          </button>
        </div>
      )}

      {state && !state.empty && ov && (
        <nav className="tabs" role="tablist">
          <button
            className={`tab-btn ${activeTab === "overview" ? "active" : ""}`}
            onClick={() => setActiveTab("overview")}
          >
            Overview
            <span className="tab-badge">{ov.overall_mastery_pct}%</span>
          </button>
          <button
            className={`tab-btn ${activeTab === "graph" ? "active" : ""}`}
            onClick={() => setActiveTab("graph")}
          >
            Knowledge Graph
            <span className="tab-badge">{ov.total_mapped_nodes}</span>
          </button>
          <button
            className={`tab-btn ${activeTab === "calibration" ? "active" : ""}`}
            onClick={() => setActiveTab("calibration")}
          >
            Calibration &amp; Gaps
            {(ov.open_misconceptions_count > 0 || ov.retests_due_count > 0) && (
              <span
                className={`tab-badge ${
                  ov.open_misconceptions_count > 0 ? "danger" : "warn"
                }`}
              >
                {ov.open_misconceptions_count + ov.retests_due_count}
              </span>
            )}
          </button>
          <button
            className={`tab-btn ${activeTab === "sessions" ? "active" : ""}`}
            onClick={() => setActiveTab("sessions")}
          >
            Sessions
            <span className="tab-badge">{ov.sessions_count}</span>
          </button>
        </nav>
      )}

      <main className="main-scroll">
        {statusError && <div className="banner danger">{statusError}</div>}

        {loading && !state && (
          <div className="card muted">Loading knowledge graph and mastery metrics...</div>
        )}

        {!loading && (!state || state.empty) && (
          <div className="card" style={{ maxWidth: 520 }}>
            <h2 style={{ margin: "0 0 8px", fontSize: 15 }}>Connect a Learning Project</h2>
            <p className="muted" style={{ margin: "0 0 12px" }}>
              Point Learn Graph at any project folder containing a <span className="mono">learn/</span>{" "}
              directory (with <span className="mono">curriculum.md</span>, <span className="mono">graph/</span>, and{" "}
              <span className="mono">ledger.jsonl</span>).
            </p>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              <input
                className="input"
                style={{ flex: "1 1 240px" }}
                type="text"
                placeholder="/path/to/your_course (folder containing learn/)"
                value={newWsPath}
                onChange={(e) => setNewWsPath(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter") handleAddWorkspace();
                }}
              />
              <button className="btn btn-primary" onClick={handleAddWorkspace}>
                Connect Workspace
              </button>
            </div>
          </div>
        )}

        {state && !state.empty && ov && (
          <>
            {activeTab === "overview" && (
              <OverviewTab
                state={state}
                canMessage={canMessage}
                onSendMessage={handleSendMessage}
                onFocusStrandInGraph={(slug) => {
                  setGraphStrandFilter(slug);
                  setActiveTab("graph");
                }}
                onGenerateReview={handleGenerateReview}
                busyReview={busyReview}
              />
            )}
            {activeTab === "graph" && (
              <KnowledgeGraphView
                key={graphStrandFilter || "all"}
                state={state}
                initialStrandFilter={graphStrandFilter}
                initialSelectedSlug={initialSelectedNode}
                canMessage={canMessage}
                onSendMessage={handleSendMessage}
              />
            )}
            {activeTab === "calibration" && (
              <CalibrationTab
                state={state}
                canMessage={canMessage}
                onSendMessage={handleSendMessage}
              />
            )}
            {activeTab === "sessions" && (
              <SessionsTab
                state={state}
                onOpenFile={handleOpenFile}
                onGenerateReview={handleGenerateReview}
                busyReview={busyReview}
                reviewNotice={reviewNotice}
              />
            )}
          </>
        )}
      </main>

      {toast && <div className="toast">{toast}</div>}

      {fileModal && (
        <div className="modal-backdrop" onClick={() => setFileModal(null)}>
          <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <strong className="mono">{fileModal.title}</strong>
              <button className="btn btn-sm" onClick={() => setFileModal(null)}>
                Close
              </button>
            </div>
            <div className="modal-body">{fileModal.content}</div>
          </div>
        </div>
      )}
    </div>
  );
};

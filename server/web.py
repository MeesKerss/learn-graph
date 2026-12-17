"""Standalone local HTTP server (--web) for using the Learn Graph dashboard
in a regular browser alongside terminal harnesses like Claude Code or Codex CLI.
"""

from __future__ import annotations

import json
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from server.parser import find_learn_root, parse_workspace
from server.review_sheet import write_review_sheet
from server.scoring import compute_dashboard_state
from server.storage import WorkspaceRegistry


def _is_inside_allowed_learn_dir(file_path: Path, registry: WorkspaceRegistry) -> bool:
    """Restrict /api/file reads strictly to files inside registered learn/ directories."""
    resolved = file_path.resolve()
    if not resolved.is_file():
        return False
    for ws in registry.list_workspaces():
        lr = find_learn_root(ws["path"])
        if lr is not None:
            try:
                resolved.relative_to(lr.resolve())
                return True
            except ValueError:
                continue
    return False


def create_web_server(
    registry: WorkspaceRegistry,
    html_path: Path,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    def _dashboard_json(workspace_path: str | None = None) -> dict[str, Any]:
        resolved = registry.resolve(workspace_path)
        workspaces = registry.list_workspaces()
        if resolved is None:
            return {
                "empty": True,
                "error": None
                if not workspace_path
                else f"No learn/ directory found under: {workspace_path}",
                "workspaces": workspaces,
            }
        ws = parse_workspace(resolved)
        state = compute_dashboard_state(ws)
        state["empty"] = False
        state["workspaces"] = workspaces
        return state

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            # Keep terminal output quiet unless debugging
            return

        def _send_json(self, obj: Any, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, html: str, status: int = HTTPStatus.OK) -> None:
            body = html.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length <= 0:
                return {}
            raw = self.rfile.read(length).decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
                return parsed if isinstance(parsed, dict) else {}
            except json.JSONDecodeError:
                return {}

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)

            if parsed.path in ("/", "/index.html", "/dashboard.html"):
                if not html_path.is_file():
                    self._send_html(
                        f"<h2>Dashboard HTML not found at {html_path}</h2>",
                        status=HTTPStatus.NOT_FOUND,
                    )
                    return
                self._send_html(html_path.read_text(encoding="utf-8"))
                return

            if parsed.path == "/api/dashboard":
                ws_param = qs.get("workspace_path", [None])[0]
                self._send_json(_dashboard_json(ws_param))
                return

            if parsed.path == "/api/file":
                raw_path = qs.get("path", [None])[0]
                if not raw_path:
                    self._send_json({"ok": False, "error": "Missing path parameter"}, HTTPStatus.BAD_REQUEST)
                    return
                target = Path(raw_path)
                if not _is_inside_allowed_learn_dir(target, registry):
                    self._send_json(
                        {"ok": False, "error": "Access denied: file outside registered learn/ directory"},
                        HTTPStatus.FORBIDDEN,
                    )
                    return
                self._send_json(
                    {
                        "ok": True,
                        "file_path": str(target.resolve()),
                        "name": target.name,
                        "content": target.read_text(encoding="utf-8", errors="replace"),
                    }
                )
                return

            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            body = self._read_json_body()

            if parsed.path == "/api/workspaces":
                raw_ws = str(body.get("workspace_path", "")).strip().strip('"').strip("'")
                if not raw_ws:
                    self._send_json({"ok": False, "error": "workspace_path is required"}, HTTPStatus.BAD_REQUEST)
                    return
                reg = registry.register(raw_ws, make_active=True)
                if reg is None:
                    cur = _dashboard_json(None)
                    cur["error"] = f"No learn/ directory found inside: {raw_ws}"
                    self._send_json(cur, HTTPStatus.OK)
                    return
                self._send_json(_dashboard_json(reg))
                return

            if parsed.path == "/api/review-sheet":
                ws_param = body.get("workspace_path")
                resolved = registry.resolve(str(ws_param) if ws_param else None)
                if resolved is None:
                    self._send_json({"ok": False, "error": "No active workspace"}, HTTPStatus.BAD_REQUEST)
                    return
                ws = parse_workspace(resolved)
                state = compute_dashboard_state(ws)
                out_path = write_review_sheet(state)
                self._send_json(
                    {
                        "ok": True,
                        "file_path": str(out_path),
                        "file_uri": out_path.as_uri(),
                        "name": out_path.name,
                        "content": out_path.read_text(encoding="utf-8"),
                    }
                )
                return

            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    return ThreadingHTTPServer((host, port), Handler)


def serve_web(
    registry: WorkspaceRegistry,
    html_path: Path,
    host: str = "127.0.0.1",
    port: int = 8765,
    open_browser: bool = True,
) -> None:
    server = create_web_server(registry=registry, html_path=html_path, host=host, port=port)
    actual_port = server.server_address[1]
    url = f"http://{host}:{actual_port}"
    print(f"Learn Graph web dashboard running at {url} (Ctrl+C to stop)", flush=True)
    if open_browser:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()

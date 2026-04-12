#!/usr/bin/env python3
"""Bounded local Temporal workflow viewer for the PostgreSQL-backed runtime."""

from __future__ import annotations

import argparse
import html
import json
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any


DEFAULT_BIND = "127.0.0.1"
DEFAULT_PORT = 8233
DEFAULT_API_BASE = "http://127.0.0.1:9243"
DEFAULT_NAMESPACE = "default"
DEFAULT_QUERY = '`ExecutionStatus`="Running"'


def coerce_text(value: Any) -> str:
    return str(value or "").strip()


def normalize_preview(value: Any, max_chars: int = 220) -> str:
    text = " ".join(coerce_text(value).split())
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3] + "..."


def fetch_json(api_base: str, path: str, query_params: dict[str, str] | None = None) -> tuple[int, Any]:
    params = {str(key): str(value) for key, value in (query_params or {}).items() if coerce_text(value)}
    query_string = urllib.parse.urlencode(params)
    url = api_base.rstrip("/") + path
    if query_string:
        url += "?" + query_string
    request = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=5.0) as response:
        payload = response.read()
        return int(response.getcode() or 200), json.loads(payload.decode("utf-8"))


def workflow_status_label(value: Any) -> str:
    text = coerce_text(value)
    if text.startswith("WORKFLOW_EXECUTION_STATUS_"):
        return text.replace("WORKFLOW_EXECUTION_STATUS_", "").replace("_", " ").title()
    return text.replace("_", " ").title()


def workflow_rows(payload: Any) -> list[dict[str, str]]:
    executions = payload.get("executions") if isinstance(payload, dict) and isinstance(payload.get("executions"), list) else []
    rows: list[dict[str, str]] = []
    for item in executions:
        if not isinstance(item, dict):
            continue
        execution = item.get("execution") if isinstance(item.get("execution"), dict) else {}
        workflow_type = item.get("type") if isinstance(item.get("type"), dict) else {}
        rows.append(
            {
                "workflowId": coerce_text(execution.get("workflowId")),
                "runId": coerce_text(execution.get("runId")),
                "typeName": coerce_text(workflow_type.get("name")),
                "status": workflow_status_label(item.get("status")),
                "startTime": coerce_text(item.get("startTime")),
                "executionTime": coerce_text(item.get("executionTime")),
                "taskQueue": coerce_text(item.get("taskQueue")),
            }
        )
    return rows


def render_workflows_page(
    *,
    namespace: str,
    query_text: str,
    rows: list[dict[str, str]],
    cluster_info: dict[str, Any] | None,
    api_base: str,
    error_text: str = "",
) -> str:
    escaped_namespace = html.escape(namespace)
    escaped_query = html.escape(query_text)
    cluster_payload = cluster_info if isinstance(cluster_info, dict) else {}
    cluster_name = html.escape(
        coerce_text(cluster_payload.get("clusterName"))
        or coerce_text(cluster_payload.get("historyShardCount"))
        or "Temporal"
    )
    api_hint = html.escape(api_base.rstrip("/") + f"/api/v1/namespaces/{namespace}/workflows")
    error_block = (
        f"<div class='error'><strong>Backend error:</strong> {html.escape(error_text)}</div>"
        if error_text
        else ""
    )
    rows_html = []
    for item in rows:
        rows_html.append(
            "<tr>"
            f"<td>{html.escape(item['workflowId'])}</td>"
            f"<td>{html.escape(item['runId'])}</td>"
            f"<td>{html.escape(item['typeName'])}</td>"
            f"<td>{html.escape(item['status'])}</td>"
            f"<td>{html.escape(item['startTime'])}</td>"
            f"<td>{html.escape(item['taskQueue'])}</td>"
            "</tr>"
        )
    if not rows_html:
        rows_html.append("<tr><td colspan='6'>No workflow executions matched the current query.</td></tr>")
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Temporal Workflow Viewer</title>
  <style>
    body {{
      font-family: Segoe UI, sans-serif;
      margin: 24px;
      background: #f6f8fb;
      color: #16202a;
    }}
    .card {{
      background: white;
      border-radius: 12px;
      padding: 20px;
      box-shadow: 0 10px 30px rgba(0,0,0,0.06);
      margin-bottom: 18px;
    }}
    h1 {{
      margin: 0 0 8px 0;
      font-size: 28px;
    }}
    .muted {{
      color: #5e6a76;
      margin-bottom: 12px;
    }}
    form {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
      align-items: center;
    }}
    input[type=text] {{
      flex: 1 1 360px;
      padding: 10px 12px;
      border: 1px solid #c9d3dd;
      border-radius: 8px;
    }}
    button {{
      padding: 10px 14px;
      border: none;
      border-radius: 8px;
      background: #0b6bcb;
      color: white;
      cursor: pointer;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 14px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 12px;
      border-bottom: 1px solid #e6ecf2;
      vertical-align: top;
      word-break: break-word;
    }}
    th {{
      background: #f3f6fa;
    }}
    .error {{
      margin-top: 12px;
      padding: 12px;
      border-radius: 8px;
      background: #fff4f4;
      color: #8d2020;
    }}
    code {{
      background: #f3f6fa;
      padding: 2px 6px;
      border-radius: 6px;
    }}
  </style>
</head>
<body>
  <div class="card">
    <h1>Temporal Workflow Viewer</h1>
    <div class="muted">Namespace <strong>{escaped_namespace}</strong> backed by <code>{cluster_name}</code>.</div>
    <form method="get" action="/namespaces/{urllib.parse.quote(namespace)}/workflows">
      <label for="query"><strong>Visibility query</strong></label>
      <input id="query" name="query" type="text" value="{escaped_query}" />
      <button type="submit">Refresh</button>
    </form>
    <div class="muted">Live API source: <code>{api_hint}</code></div>
    {error_block}
  </div>
  <div class="card">
    <table>
      <thead>
        <tr>
          <th>Workflow ID</th>
          <th>Run ID</th>
          <th>Type</th>
          <th>Status</th>
          <th>Start Time</th>
          <th>Task Queue</th>
        </tr>
      </thead>
      <tbody>
        {''.join(rows_html)}
      </tbody>
    </table>
  </div>
</body>
</html>"""


class TemporalUiHandler(BaseHTTPRequestHandler):
    api_base: str = DEFAULT_API_BASE
    default_namespace: str = DEFAULT_NAMESPACE

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_text(self, status: int, content_type: str, payload: str) -> None:
        encoded = payload.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_json(self, status: int, payload: Any) -> None:
        self._send_text(status, "application/json; charset=utf-8", json.dumps(payload, ensure_ascii=False))

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        if path == "/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "ok": True,
                    "apiBase": self.api_base,
                    "defaultNamespace": self.default_namespace,
                },
            )
            return
        if path == "/":
            location = "/namespaces/default/workflows?" + urllib.parse.urlencode({"query": DEFAULT_QUERY})
            self.send_response(HTTPStatus.FOUND)
            self.send_header("Location", location)
            self.end_headers()
            return
        if path.startswith("/api/v1/"):
            try:
                status, payload = fetch_json(self.api_base, path, {key: values[-1] for key, values in query.items() if values})
                self._send_json(status, payload)
            except urllib.error.HTTPError as exc:
                body = exc.read().decode("utf-8", errors="replace")
                self._send_text(int(exc.code or 500), "application/json; charset=utf-8", body)
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_GATEWAY, {"error": coerce_text(exc) or "backend_proxy_failed"})
            return
        parts = [part for part in path.split("/") if part]
        if len(parts) == 3 and parts[0] == "namespaces" and parts[2] == "workflows":
            namespace = urllib.parse.unquote(parts[1]) or self.default_namespace
            query_text = coerce_text((query.get("query") or [DEFAULT_QUERY])[-1]) or DEFAULT_QUERY
            cluster_info: dict[str, Any] | None = None
            workflows_payload: dict[str, Any] | None = None
            error_text = ""
            try:
                _status, cluster_info_raw = fetch_json(self.api_base, "/api/v1/cluster-info")
                cluster_info = cluster_info_raw if isinstance(cluster_info_raw, dict) else {}
            except Exception as exc:
                error_text = normalize_preview(exc, 320)
            try:
                _status, workflows_raw = fetch_json(
                    self.api_base,
                    f"/api/v1/namespaces/{urllib.parse.quote(namespace)}/workflows",
                    {"query": query_text},
                )
                workflows_payload = workflows_raw if isinstance(workflows_raw, dict) else {}
            except Exception as exc:
                error_text = normalize_preview(exc, 320)
                workflows_payload = {}
            html_payload = render_workflows_page(
                namespace=namespace,
                query_text=query_text,
                rows=workflow_rows(workflows_payload),
                cluster_info=cluster_info,
                api_base=self.api_base,
                error_text=error_text,
            )
            self._send_text(HTTPStatus.OK, "text/html; charset=utf-8", html_payload)
            return
        self._send_text(HTTPStatus.NOT_FOUND, "text/plain; charset=utf-8", "Not Found")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Bounded local Temporal workflow viewer")
    parser.add_argument("--workspace", default=r"C:\OpenClaw Brain FastLane\workspace")
    parser.add_argument("--bind", default=DEFAULT_BIND)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--api-base", default=DEFAULT_API_BASE)
    parser.add_argument("--namespace", default=DEFAULT_NAMESPACE)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    _workspace = pathlib.Path(args.workspace).resolve()
    TemporalUiHandler.api_base = coerce_text(args.api_base) or DEFAULT_API_BASE
    TemporalUiHandler.default_namespace = coerce_text(args.namespace) or DEFAULT_NAMESPACE
    server = ThreadingHTTPServer((coerce_text(args.bind) or DEFAULT_BIND, int(args.port or DEFAULT_PORT)), TemporalUiHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

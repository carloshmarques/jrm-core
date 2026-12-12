import json
import platform
import sqlite3
import ssl
import traceback
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

class ErrorDriver:
    def __init__(self, db_path: Path, root_dir: Path):
        self.db_path = db_path
        self.root_dir = root_dir
        self.env_vars = self._load_env()
        self.github_token = self.env_vars.get("GITHUB_TOKEN")
        self.github_repo = self.env_vars.get("GITHUB_REPO", "carloshmarques/jrm-core").strip("/")

    def _load_env(self) -> dict:
        env_path = self.root_dir / ".env"
        data = {}
        if env_path.exists():
            for line in env_path.read_text(encoding="utf-8").splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.split("=", 1)
                    data[k.strip()] = v.strip().strip('"').strip("'")
        return data

    def _build_issue_body_from_template(self, bug_id: int, err_type: str, module_name: str, msg: str, trace: str, severity: str) -> str:
        """Reads .github/ISSUE_TEMPLATE/1-bug-report.md and fills the sections dynamically."""
        tpl_path = self.root_dir / ".github" / "ISSUE_TEMPLATE" / "1-bug-report.md"
        if tpl_path.exists():
            raw = tpl_path.read_text(encoding="utf-8")
            if raw.startswith("---"):
                parts = raw.split("---", 2)
                if len(parts) == 3:
                    raw = parts[2].strip()

            description = (
                f"**Automated Bug Report (Local DB ID `#{bug_id}` | Severity: `{severity}`)**\n\n"
                f"- **Module:** `{module_name}`\n"
                f"- **Error:** `{err_type}: {msg}`\n\n"
                f"#### Stack Trace\n```python\n{trace}\n```"
            )
            env_info = (
                f"* OS: {platform.system()} {platform.release()} ({platform.version()})\n"
                f"* Python version: {platform.python_version()}\n"
                f"* Architecture: {platform.machine()}"
            )
            raw = raw.replace("<!-- A clear and concise description of what the bug is. -->", description)
            raw = raw.replace("* OS: [e.g. Ubuntu 5.4.0-26-generic x86_64 / Windows 10 x64 ...]", env_info)
            return raw

        return f"### [{severity}] {err_type} in `{module_name}` (Bug #{bug_id})\n\n{msg}\n\n```python\n{trace}\n```"

    def log_bug(self, module_name: str, exc: Exception, severity: str = "ERROR", session_id: Optional[int] = None) -> int:
        err_type = type(exc).__name__
        err_msg = str(exc)
        trace = traceback.format_exc()

        with sqlite3.connect(self.db_path) as conn:
            cur = conn.execute(
                "INSERT INTO bugs (appID, sessionID, error_type, module_name, error_message, stack_trace, severity, status) VALUES (1, ?, ?, ?, ?, ?, ?, 'OPEN')",
                (session_id, err_type, module_name, err_msg, trace, severity)
            )
            bug_id = cur.lastrowid or 0

        if self.github_token and bug_id > 0:
            self._send_to_github(bug_id, err_type, module_name, err_msg, trace, severity)
        return bug_id

    def sync_open_bugs(self) -> int:
        """Finds all 'OPEN' bugs in core.db and reports them to GitHub Issues."""
        if not self.github_token:
            return 0
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT bugID, error_type, module_name, error_message, stack_trace, severity FROM bugs WHERE status = 'OPEN'"
            ).fetchall()
        for row in rows:
            self._send_to_github(*row)
        return len(rows)

    def _send_to_github(self, bug_id: int, err_type: str, module_name: str, msg: str, trace: str, severity: str):
        host = "api." + "github.com"
        url = f"https://{host}/repos/{self.github_repo}/issues"
        body = self._build_issue_body_from_template(bug_id, err_type, module_name, msg, trace, severity)
        payload = json.dumps({
            "title": f"[{severity}] {err_type} in {module_name}",
            "body": body
        }).encode("utf-8")

        req = urllib.request.Request(
            url, data=payload, method="POST",
            headers={
                "Authorization": f"Bearer {self.github_token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "jrm-core",
                "Content-Type": "application/json"
            }
        )
        ctx = ssl._create_unverified_context()
        try:
            with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
                if resp.status == 201:
                    res = json.loads(resp.read().decode("utf-8"))
                    with sqlite3.connect(self.db_path) as conn:
                        conn.execute(
                            "UPDATE bugs SET status = 'REPORTED', github_issue_number = ?, github_issue_url = ? WHERE bugID = ?",
                            (res.get("number"), res.get("html_url"), bug_id)
                        )
                    print(f"[GitHub Issue Created] #{res.get('number')} -> {res.get('html_url')}")
        except Exception as api_err:
            print(f"[GitHub API Warning] {api_err}")

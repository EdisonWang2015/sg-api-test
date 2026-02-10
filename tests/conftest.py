import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest
import os
import shutil
import socket
import subprocess
import time
import webbrowser

from src.allure_summary import load_allure_summary
from src.dingtalk import send_allure_report


def pytest_addoption(parser):
    parser.addoption(
        "--project",
        action="store",
        default=os.getenv("PROJECT"),
        help="Run tests for a specific project (e.g. producer or pf).",
    )


def _get_selected_project(config):
    value = config.getoption("--project") or os.getenv("PROJECT")
    if not value:
        return None
    value = str(value).strip().lower()
    return value or None


def pytest_ignore_collect(collection_path, config):
    project = _get_selected_project(config)
    if not project:
        return False

    root = Path(config.rootpath)
    tests_root = root / "tests" / "projects"
    allowed_dir = tests_root / project

    try:
        path_obj = Path(str(collection_path))
    except Exception:
        return False

    if tests_root == path_obj:
        return False

    if tests_root in path_obj.parents:
        # Only collect under the selected project
        return not (allowed_dir == path_obj or allowed_dir in path_obj.parents)

    return False


@pytest.fixture
def attach_html(request):
    """
    Attach custom HTML blocks into pytest-html report.
    """
    def _attach(title: str, html: str):
        plugin = request.config.pluginmanager.getplugin("html")
        if plugin is None:
            return
        extras = getattr(request.node, "extras", [])
        extras.append(plugin.extras.html(f"<h3>{title}</h3>{html}"))
        request.node.extras = extras

    return _attach


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        extras = getattr(item, "extras", [])
        report.extras = extras


def _port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def _kill_port_listener(port: int):
    try:
        result = subprocess.run(
            ["lsof", "-t", f"-iTCP:{port}", "-sTCP:LISTEN"],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            return
        for pid in result.stdout.split():
            if pid.isdigit():
                subprocess.run(["kill", "-9", pid], check=False)
    except Exception:
        # Best-effort only
        pass


def pytest_sessionfinish(session, exitstatus):
    root = Path(session.config.rootpath)
    results_dir = root / "reports" / "allure-results"
    if not results_dir.exists():
        return

    host = os.getenv("ALLURE_SERVER_HOST", "127.0.0.1")
    port = int(os.getenv("ALLURE_SERVER_PORT", "39999"))
    url = f"http://{host}:{port}"
    open_url = url
    if host == "0.0.0.0":
        open_url = f"http://127.0.0.1:{port}"

    # Auto open Allure report after test run
    if os.getenv("AUTO_OPEN_ALLURE", "1") == "1" and shutil.which("allure") is not None:
        # Always restart to ensure report reflects latest results
        try:
            subprocess.run(["pkill", "-f", "allure serve"], check=False)
        except Exception:
            pass
        _kill_port_listener(port)
        time.sleep(0.3)

        log_path = root / "reports" / "allure-serve.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "ab") as log_file:
            subprocess.Popen(
                ["allure", "serve", str(results_dir), "--host", host, "--port", str(port)],
                stdout=log_file,
                stderr=log_file,
            )
        time.sleep(1)

        try:
            webbrowser.open(open_url)
        except Exception:
            # Best-effort only; do not fail test run
            pass

    _send_dingtalk_report(session, results_dir, host, port)


def _send_dingtalk_report(session, results_dir: Path, host: str, port: int) -> None:
    webhook = os.getenv("DINGTALK_WEBHOOK", "").strip()
    keyword = os.getenv("DINGTALK_KEYWORD", "").strip()
    if not webhook or not keyword:
        return

    summary = load_allure_summary(results_dir)
    project = _get_selected_project(session.config) or "all"
    publish_host = os.getenv("ALLURE_PUBLISH_HOST", "").strip() or None
    explicit_url = os.getenv("ALLURE_REPORT_URL", "").strip() or None

    try:
        send_allure_report(
            webhook=webhook,
            keyword=keyword,
            summary=summary,
            server_host=host,
            server_port=port,
            publish_host=publish_host,
            explicit_url=explicit_url,
            project=project,
        )
    except Exception:
        # Best-effort only; do not fail test run
        pass

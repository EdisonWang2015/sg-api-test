from __future__ import annotations

import socket
from datetime import datetime
from typing import Optional

import requests

from .allure_summary import AllureSummary


def _guess_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except Exception:
        pass

    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass

    return ""


def resolve_report_url(
    *,
    server_host: str,
    server_port: int,
    publish_host: Optional[str] = None,
    explicit_url: Optional[str] = None,
) -> str:
    if explicit_url:
        return explicit_url

    host = (publish_host or server_host or "").strip()
    if host in {"0.0.0.0", "127.0.0.1", "localhost", ""}:
        guessed = _guess_local_ip()
        if guessed:
            host = guessed

    if not host:
        host = "127.0.0.1"

    return f"http://{host}:{server_port}"


def build_markdown_payload(
    *,
    keyword: str,
    summary: AllureSummary,
    report_url: str,
    project: Optional[str] = None,
) -> dict:
    title = "接口自动化测试报告"

    def color_text(value: int, color: str) -> str:
        return f"<font color=\"{color}\"><b>{value}</b></font>"

    total_text = color_text(summary.total, "#34495e")
    passed_text = color_text(summary.passed, "#2ecc71")
    failed_text = color_text(summary.failed, "#e74c3c")
    broken_text = color_text(summary.broken, "#f39c12")
    skipped_text = color_text(summary.skipped, "#3498db")
    unknown_text = color_text(summary.unknown, "#9b59b6")

    text_lines = [
        f"### {title}",
    ]

    text_lines.extend(
        [
            f"- 总计: {total_text}",
            f"- 通过: {passed_text}",
            f"- 失败: {failed_text}",
            f"- 阻塞: {broken_text}",
            f"- 跳过: {skipped_text}",
            f"- 未知: {unknown_text}",
            f"- 通过率: <b>{summary.pass_rate:.1%}</b>",
            f"- 结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            f"[点击查看 Allure 报告]({report_url})",
        ]
    )

    return {
        "msgtype": "markdown",
        "markdown": {"title": title, "text": "\n".join(text_lines)},
        "at": {"isAtAll": False},
    }


def send_dingtalk_message(webhook: str, payload: dict, timeout: int = 10) -> None:
    resp = requests.post(webhook, json=payload, timeout=timeout)
    resp.raise_for_status()


def send_allure_report(
    *,
    webhook: str,
    keyword: str,
    summary: AllureSummary,
    server_host: str,
    server_port: int,
    publish_host: Optional[str] = None,
    explicit_url: Optional[str] = None,
    project: Optional[str] = None,
) -> str:
    report_url = resolve_report_url(
        server_host=server_host,
        server_port=server_port,
        publish_host=publish_host,
        explicit_url=explicit_url,
    )
    payload = build_markdown_payload(
        keyword=keyword,
        summary=summary,
        report_url=report_url,
        project=project,
    )
    send_dingtalk_message(webhook, payload)
    return report_url

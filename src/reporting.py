from __future__ import annotations

import html
import json
from typing import Any, Dict


def _pretty(obj: Any) -> str:
    try:
        return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True)
    except Exception:
        return str(obj)


def build_exchange_html(request_info: Dict[str, Any], response_info: Dict[str, Any]) -> str:
    req_text = html.escape(_pretty(request_info))
    resp_text = html.escape(_pretty(response_info))

    return (
        "<details open>"
        "<summary><strong>API Exchange</strong></summary>"
        "<div style='margin-top:8px'>"
        "<div><strong>Request</strong></div>"
        f"<pre>{req_text}</pre>"
        "<div><strong>Response</strong></div>"
        f"<pre>{resp_text}</pre>"
        "</div>"
        "</details>"
    )

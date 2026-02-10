from __future__ import annotations

from typing import Any, Dict, Optional

import requests

from .config import Settings


class ApiClient:
    def __init__(self, settings: Settings):
        self._base_url = settings.api_base_url.rstrip("/")
        self._session = requests.Session()
        self._session.headers.update(
            {
                "Cookie": settings.api_cookie,
                "Content-Type": "application/json",
                "Accept": "application/json, text/plain, */*",
                "User-Agent": settings.api_user_agent,
            }
        )

    def get(self, path: str, params: Optional[Dict[str, Any]] = None, timeout: int = 30):
        return self._session.get(self._base_url + path, params=params, timeout=timeout)

    def post(self, path: str, json: Optional[Dict[str, Any]] = None, timeout: int = 30):
        return self._session.post(self._base_url + path, json=json, timeout=timeout)

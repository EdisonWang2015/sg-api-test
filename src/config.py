from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


load_dotenv()


def _get_env(name: str, default: Optional[str] = None, required: bool = False) -> str:
    value = os.getenv(name, default)
    if required and (value is None or value == ""):
        raise RuntimeError(f"Missing required env var: {name}")
    return value if value is not None else ""


def _get_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    return int(raw)


def _parse_shop_id_from_cookie(cookie: str) -> Optional[int]:
    if not cookie:
        return None
    m = re.search(r"(?:^|;)\s*sp_id=([0-9]+)", cookie)
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


@dataclass(frozen=True)
class Settings:
    api_base_url: str
    api_cookie: str
    api_user_agent: str

    db_host: str
    db_port: int
    db_user: str
    db_password: str
    db_name: str

    shop_id: int

    category_name: str
    group_name: str
    goods_name: str
    factory_name: str
    supplier_name: str

    seed_before_test: bool
    cleanup_after_test: bool


def load_settings() -> Settings:
    api_cookie = _get_env("API_COOKIE", required=True)
    shop_id = _get_int("SHOP_ID", 0)
    if not shop_id:
        parsed = _parse_shop_id_from_cookie(api_cookie)
        if parsed:
            shop_id = parsed
    if not shop_id:
        raise RuntimeError("SHOP_ID is required (or provide sp_id in API_COOKIE)")

    return Settings(
        api_base_url=_get_env("API_BASE_URL", required=True),
        api_cookie=api_cookie,
        api_user_agent=_get_env("API_USER_AGENT", default="androidpfbosstabletapp"),
        db_host=_get_env("DB_HOST", required=True),
        db_port=_get_int("DB_PORT", 3306),
        db_user=_get_env("DB_USER", required=True),
        db_password=_get_env("DB_PASSWORD", required=True),
        db_name=_get_env("DB_NAME", required=True),
        shop_id=shop_id,
        category_name=_get_env("AUTO_TEST_CATEGORY_NAME", default="AUTO_TEST_CATEGORY"),
        group_name=_get_env("AUTO_TEST_GROUP_NAME", default="AUTO_TEST_GROUP"),
        goods_name=_get_env("AUTO_TEST_GOODS_NAME", default="AUTO_TEST_GOODS"),
        factory_name=_get_env("AUTO_TEST_FACTORY_NAME", default="AUTO_TEST_FACTORY"),
        supplier_name=_get_env("AUTO_TEST_SUPPLIER_NAME", default="AUTO_TEST_SUPPLIER"),
        seed_before_test=_get_env("SEED_BEFORE_TEST", default="1") == "1",
        cleanup_after_test=_get_env("CLEANUP_AFTER_TEST", default="0") == "1",
    )

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .config import Settings
from .db import Database


@dataclass(frozen=True)
class BaseData:
    shop_id: int
    category_id: int
    group_id: int
    goods_id: int
    sale_unit_id: int
    sale_unit_measure_type: int
    producer_factory_id: int
    supplier_id: int


def ensure_base_data(db: Database, settings: Settings) -> BaseData:
    if settings.seed_before_test:
        seed_sql = Path(__file__).resolve().parent / "seed_base.sql"
        sql_text = seed_sql.read_text(encoding="utf-8")
        rendered = _render_seed_sql(
            sql_text,
            {
                "SHOP_ID": settings.shop_id,
                "CATEGORY_NAME": settings.category_name,
                "GROUP_NAME": settings.group_name,
                "GOODS_NAME": settings.goods_name,
                "FACTORY_NAME": settings.factory_name,
                "SUPPLIER_NAME": settings.supplier_name,
            },
        )
        db.execute_script(rendered)

    category = db.query_one(
        "SELECT id FROM goods_category WHERE category_name=%s LIMIT 1",
        (settings.category_name,),
    )
    group = db.query_one(
        "SELECT id FROM goods_group WHERE shop_id=%s AND name=%s LIMIT 1",
        (settings.shop_id, settings.group_name),
    )
    goods = db.query_one(
        "SELECT id FROM goods WHERE shop_id=%s AND name=%s AND active=1 LIMIT 1",
        (settings.shop_id, settings.goods_name),
    )
    sale_unit = None
    if goods:
        sale_unit = db.query_one(
            """
            SELECT id, measure_type FROM goods_unit_info
            WHERE goods_id=%s AND is_sale_unit IN (1,2)
            ORDER BY is_sale_unit DESC, level ASC
            LIMIT 1
            """,
            (goods["id"],),
        )
    factory = db.query_one(
        "SELECT id FROM producer_factory WHERE shop_id=%s AND name=%s AND status=1 LIMIT 1",
        (settings.shop_id, settings.factory_name),
    )
    supplier = db.query_one(
        "SELECT id FROM producer_purchase_supplier WHERE shop_id=%s AND supplier_name=%s AND status=1 LIMIT 1",
        (settings.shop_id, settings.supplier_name),
    )

    _assert_found("goods_category", category)
    _assert_found("goods_group", group)
    _assert_found("goods", goods)
    _assert_found("goods_unit_info (sale unit)", sale_unit)
    _assert_found("producer_factory", factory)
    _assert_found("producer_purchase_supplier", supplier)

    return BaseData(
        shop_id=settings.shop_id,
        category_id=category["id"],
        group_id=group["id"],
        goods_id=goods["id"],
        sale_unit_id=sale_unit["id"],
        sale_unit_measure_type=int(sale_unit["measure_type"]),
        producer_factory_id=factory["id"],
        supplier_id=supplier["id"],
    )


def cleanup_purchase_order(db: Database, purchase_order_id: int) -> None:
    # 删除子表数据（按依赖顺序）
    db.execute(
        """
        DELETE FROM producer_purchase_photo_record_data
        WHERE sale_record_id IN (
            SELECT id FROM producer_purchase_sale_record WHERE purchase_order_id=%s
        )
        """,
        (purchase_order_id,),
    )
    db.execute(
        "DELETE FROM producer_purchase_sale_record WHERE purchase_order_id=%s",
        (purchase_order_id,),
    )
    db.execute(
        "DELETE FROM producer_purchase_photo_order_data WHERE purchase_order_id=%s",
        (purchase_order_id,),
    )
    db.execute(
        "DELETE FROM producer_purchase_order_define_link_field WHERE purchase_order_id=%s",
        (purchase_order_id,),
    )
    db.execute(
        "DELETE FROM purchase_basket_record WHERE purchase_order_id=%s",
        (purchase_order_id,),
    )
    db.execute(
        "DELETE FROM producer_purchase_order_remark WHERE id=%s",
        (purchase_order_id,),
    )
    db.execute(
        "DELETE FROM producer_purchase_order WHERE id=%s",
        (purchase_order_id,),
    )


def _render_seed_sql(sql_text: str, context: dict) -> str:
    rendered = sql_text
    for key, value in context.items():
        placeholder = "{{" + key + "}}"
        rendered = rendered.replace(placeholder, _sql_literal(value))
    return rendered


def _sql_literal(value) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return str(value)
    # escape single quotes
    safe = str(value).replace("'", "''")
    return f"'{safe}'"


def _assert_found(name: str, row: Optional[dict]) -> None:
    if not row:
        raise RuntimeError(
            f"Missing base data: {name}. Please check seed_base.sql or existing data."
        )

from __future__ import annotations

from datetime import date
from uuid import uuid4

import pytest
import allure

from src.api_client import ApiClient
from src.config import load_settings
from src.db import Database
from src.fixtures import BaseData, cleanup_purchase_order, ensure_base_data
from src.reporting import build_exchange_html


@pytest.fixture(scope="session")
def settings():
    return load_settings()


@pytest.fixture(scope="session")
def db(settings):
    return Database(settings)


@pytest.fixture(scope="session")
def base_data(db, settings) -> BaseData:
    return ensure_base_data(db, settings)


@pytest.fixture()
def api_client(settings):
    return ApiClient(settings)


@pytest.fixture()
def test_run_id() -> str:
    return uuid4().hex[:8]


def _build_goods_item(base_data: BaseData):
    fact_price = 5.0
    if base_data.sale_unit_measure_type == 2:
        weight = 10.0
        quantity = 0.0
        storage = weight
        gross_weight = weight
    else:
        quantity = 10.0
        weight = 0.0
        storage = quantity
        gross_weight = 0.0

    total_money = storage * fact_price

    return {
        "goods_id": base_data.goods_id,
        "sale_unit_id": base_data.sale_unit_id,
        "quantity": quantity,
        "weight": weight,
        "gross_weight": gross_weight,
        "tare_weight": 0,
        "basket_fact_weight": 0,
        "basket_tare_weight": 0,
        "other_tare_weight": 0,
        "fact_price": fact_price,
        "total_money": total_money,
        "discount_money": 0,
        "sales_deposit_money": 0,
        "basket_id": 0,
        "set_change_total": 0,
        "deduct_weight": 0,
        "deduct_mode": -1,
        "deduct_factor": 0,
        "quantity_cal_text": "2+3+5",
    }


@allure.feature("采购单")
@allure.story("草稿单创建与详情校验")
@allure.tag("smoke", "regression")
@allure.label("priority", "P0")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("创建采购单草稿并校验详情接口")
@allure.description(
    "验证点：\n"
    "1) 创建草稿单接口返回 200 且 success=true；\n"
    "2) 数据库中 producer_purchase_order 有对应记录；\n"
    "3) 数据库中 producer_purchase_order_remark remark 正确；\n"
    "4) 数据库中 producer_purchase_sale_record 有对应流水；\n"
    "5) 详情接口返回 200 且 success=true，返回包含 purchase_sale_list。"
)
@pytest.mark.smoke
@pytest.mark.regression
def test_create_purchase_order_sketch(api_client, db, base_data, test_run_id, attach_html, settings):
    purchase_order_id = None
    payload = {
        "create_date": date.today().strftime("%Y-%m-%d"),
        "producer_factory_id": base_data.producer_factory_id,
        "category_id": base_data.category_id,
        "supplier_id": base_data.supplier_id,
        "remark": f"AUTO_TEST_{test_run_id}",
        "goods_list": [
            _build_goods_item(base_data),
        ],
        "basket_list": [],
        "fund_account_list": [],
        "erase_money": 0,
        "fact_total_money": None,
        "define_fields_ls": [],
        "local_order_id": f"AUTO_TEST_{test_run_id}",
    }

    try:
        with allure.step("调用草稿单创建接口"):
            resp = api_client.post("/api/producer/pad/purchase_order/sketch/create", json=payload)
        try:
            resp_body = resp.json()
        except Exception:
            resp_body = resp.text

        request_info = {
            "method": "POST",
            "url": resp.request.url,
            "payload": payload,
        }
        response_info = {
            "status_code": resp.status_code,
            "body": resp_body,
        }
        attach_html("Request/Response", build_exchange_html(request_info, response_info))
        allure.attach(
            str(request_info),
            name="Create Request",
            attachment_type=allure.attachment_type.TEXT,
        )
        allure.attach(
            str(response_info),
            name="Create Response",
            attachment_type=allure.attachment_type.TEXT,
        )

        assert resp.status_code == 200, f"HTTP {resp.status_code}: {resp.text}"
        data = resp_body if isinstance(resp_body, dict) else resp.json()
        assert data.get("success"), f"API failed: {data}"

        purchase_order_id = data["data"]["purchase_order_id"]

        # 详情接口校验
        with allure.step("调用详情接口并校验返回"):
            detail_resp = api_client.get(
                "/api/easy/producer/purchase/order/detail",
                params={"purchase_order_id": purchase_order_id},
            )
        try:
            detail_body = detail_resp.json()
        except Exception:
            detail_body = detail_resp.text

        detail_request = {
            "method": "GET",
            "url": detail_resp.request.url,
            "params": {"purchase_order_id": purchase_order_id},
        }
        detail_response = {
            "status_code": detail_resp.status_code,
            "body": detail_body,
        }
        attach_html("Detail Request/Response", build_exchange_html(detail_request, detail_response))
        allure.attach(
            str(detail_request),
            name="Detail Request",
            attachment_type=allure.attachment_type.TEXT,
        )
        allure.attach(
            str(detail_response),
            name="Detail Response",
            attachment_type=allure.attachment_type.TEXT,
        )

        assert detail_resp.status_code == 200, f"Detail HTTP {detail_resp.status_code}: {detail_resp.text}"
        assert isinstance(detail_body, dict) and detail_body.get("success"), f"Detail API failed: {detail_body}"
        detail_data = detail_body.get("data", {}).get("data", {})
        assert int(detail_data.get("id", 0)) == purchase_order_id
        assert detail_data.get("purchase_sale_list"), "Detail should include purchase_sale_list"

        order_row = db.query_one(
            "SELECT id, shop_id, total_money FROM producer_purchase_order WHERE id=%s",
            (purchase_order_id,),
        )
        assert order_row is not None, "Order not found in DB"
        assert int(order_row["shop_id"]) == base_data.shop_id

        remark_row = db.query_one(
            "SELECT remark FROM producer_purchase_order_remark WHERE id=%s",
            (purchase_order_id,),
        )
        assert remark_row is not None, "Order remark not found in DB"
        assert f"AUTO_TEST_{test_run_id}" in (remark_row.get("remark") or "")

        sale_row = db.query_one(
            "SELECT id, goods_id FROM producer_purchase_sale_record WHERE purchase_order_id=%s",
            (purchase_order_id,),
        )
        assert sale_row is not None, "Sale record not found in DB"
        assert int(sale_row["goods_id"]) == base_data.goods_id
    finally:
        if purchase_order_id and settings.cleanup_after_test:
            cleanup_purchase_order(db, purchase_order_id)

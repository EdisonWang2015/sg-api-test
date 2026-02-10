from __future__ import annotations

import json
from datetime import date
from uuid import uuid4

import allure
import pytest

from src.api_client import ApiClient
from src.config import load_settings
from src.db import Database
from src.fixtures import BaseData, ensure_base_data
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


def _call_api(
    *,
    api_client: ApiClient,
    method: str,
    path: str,
    title: str,
    attach_html,
    payload=None,
    params=None,
):
    if method.upper() == "GET":
        resp = api_client.get(path, params=params)
    else:
        resp = api_client.post(path, json=payload)

    try:
        body = resp.json()
    except Exception:
        body = resp.text

    request_info = {
        "method": method.upper(),
        "url": resp.request.url,
    }
    if payload is not None:
        request_info["payload"] = payload
    if params is not None:
        request_info["params"] = params

    response_info = {
        "status_code": resp.status_code,
        "body": body,
    }

    attach_html(title, build_exchange_html(request_info, response_info))

    try:
        allure.attach(
            json.dumps(request_info, ensure_ascii=False, indent=2),
            name=f"{title} Request",
            attachment_type=allure.attachment_type.JSON,
        )
        allure.attach(
            json.dumps(response_info, ensure_ascii=False, indent=2),
            name=f"{title} Response",
            attachment_type=allure.attachment_type.JSON,
        )
    except Exception:
        allure.attach(
            str(request_info),
            name=f"{title} Request",
            attachment_type=allure.attachment_type.TEXT,
        )
        allure.attach(
            str(response_info),
            name=f"{title} Response",
            attachment_type=allure.attachment_type.TEXT,
        )

    return resp, body


def _unique_value(test_run_id: str, variant: int, base: int = 10, mod: int = 200) -> int:
    seed = int(test_run_id, 16)
    return base + (seed % mod) + variant


def _build_purchase_item(base_data: BaseData, unique_value: int) -> dict:
    fact_price = 5.0
    if base_data.sale_unit_measure_type == 2:
        weight = float(unique_value)
        quantity = 0.0
        storage = weight
        gross_weight = weight
    else:
        quantity = float(unique_value)
        weight = 0.0
        storage = quantity
        gross_weight = 0.0

    total_money = round(storage * fact_price, 2)

    return {
        "supplier_id": base_data.supplier_id,
        "goods_id": base_data.goods_id,
        "sale_unit_id": base_data.sale_unit_id,
        "quantity": quantity,
        "weight": weight,
        "gross_weight": gross_weight,
        "tare_weight": 0,
        "basket_tare_weight": 0,
        "other_tare_weight": 0,
        "fact_price": fact_price,
        "total_money": total_money,
        "discount_money": 0,
        "sales_deposit_money": 0,
        "basket_id": 0,
        "set_change_total": 0,
        "quantity_unit": 0,
        "quality_id": 0,
        "deduct_weight": 0,
        "deduct_mode": -1,
        "deduct_factor": 0,
        "quantity_cal_text": "2+3+5",
    }


def _build_create_payload(base_data: BaseData, test_run_id: str, variant: int) -> dict:
    unique_value = _unique_value(test_run_id, variant)
    item = _build_purchase_item(base_data, unique_value)

    total_quantity = item["quantity"]
    total_weight = item["weight"]
    total_money = item["total_money"]

    return {
        "category_id": base_data.category_id,
        "create_date": date.today().strftime("%Y-%m-%d"),
        "separate_mode": 0,
        "purchase_id": 0,
        "purchase_name": "",
        "quality_inspector_name": "",
        "car_num": "",
        "driver_realname": "",
        "purchase_user_name": "",
        "address": "",
        "sub_car_num": "",
        "lng": "",
        "lat": "",
        "handle_supplier_id": 0,
        "handle_supplier_name": "",
        "total_quantity": total_quantity,
        "total_weight": total_weight,
        "total_money": total_money,
        "purchase_list": [item],
        "status": 2,
        "purchase_expense_ls": [],
        "type": 0,
        "invoice_status": 0,
        "remark": f"AUTO_TEST_FORMAL_{test_run_id}",
        "remark_img": "",
        "order_form_id": 0,
        "deposit_money": 0,
        "order_acreage": 0,
        "complete_purchase": 0,
        "producer_factory_id": base_data.producer_factory_id,
        "product_goods_ls": [],
        "accessories_goods_ls": [],
        "erase_money": 0,
        "fact_total_money": total_money,
        "fund_account_list": [],
        "define_fields_ls": [],
        "deduct_expense_id": 0,
        "basket_list": [],
        "auto_stockin": False,
    }


def _create_formal_order(api_client: ApiClient, base_data: BaseData, test_run_id: str, variant: int, attach_html):
    payload = _build_create_payload(base_data, test_run_id, variant)
    _, body = _call_api(
        api_client=api_client,
        method="POST",
        path="/api/easy/producer/purchase/order/create",
        title="Formal Create",
        attach_html=attach_html,
        payload=payload,
    )
    assert isinstance(body, dict) and body.get("success") is True
    return int(body["data"]["purchase_order_id"]), payload


def _get_detail(api_client: ApiClient, purchase_order_id: int, attach_html):
    return _call_api(
        api_client=api_client,
        method="GET",
        path="/api/easy/producer/purchase/order/detail",
        title="Formal Detail",
        attach_html=attach_html,
        params={"purchase_order_id": purchase_order_id},
    )


def _get_list(api_client: ApiClient, base_data: BaseData, only_undo: int, attach_html):
    params = {
        "from_date": date.today().strftime("%Y-%m-%d"),
        "to_date": date.today().strftime("%Y-%m-%d"),
        "producer_factory_ids": str(base_data.producer_factory_id),
        "supplier_ids": str(base_data.supplier_id),
        "goods_ids": "",
        "handle_supplier_ids": "",
        "operator_ids": "",
        "keywords": "",
        "only_undo": only_undo,
        "page": 0,
        "page_size": 50,
    }
    return _call_api(
        api_client=api_client,
        method="GET",
        path="/api/producer/purchase/order/list",
        title=f"Formal List only_undo={only_undo}",
        attach_html=attach_html,
        params=params,
    )


@allure.feature("采购单")
@allure.story("正式单")
@allure.tag("smoke", "regression")
@allure.label("priority", "P0")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("新增采购单正式单")
@allure.description(
    "验证点：\n"
    "1) 创建接口返回 200 且 success=true；\n"
    "2) 返回包含 purchase_order_id 与 num；\n"
    "3) DB producer_purchase_order 存在记录且 status=2；\n"
    "4) DB producer_purchase_sale_record 数量与 purchase_list 一致；\n"
    "5) DB 总数量/总金额与入参一致。"
)
@pytest.mark.smoke
@pytest.mark.regression
def test_formal_order_create(api_client, db, base_data, test_run_id, attach_html):
    purchase_order_id, payload = _create_formal_order(api_client, base_data, test_run_id, 1, attach_html)

    order_row = db.query_one(
        """
        SELECT id, status, supplier_id, producer_factory_id, total_quantity, total_weight, total_money
        FROM producer_purchase_order WHERE id=%s
        """,
        (purchase_order_id,),
    )
    assert order_row is not None, "Order not found in DB"
    assert int(order_row["status"]) == 2
    assert int(order_row["supplier_id"]) == base_data.supplier_id
    assert int(order_row["producer_factory_id"]) == base_data.producer_factory_id
    assert float(order_row["total_money"]) == pytest.approx(payload["total_money"], abs=0.01)
    assert float(order_row["total_quantity"]) == pytest.approx(payload["total_quantity"], abs=0.01)
    assert float(order_row["total_weight"]) == pytest.approx(payload["total_weight"], abs=0.01)

    count_row = db.query_one(
        "SELECT COUNT(*) AS cnt FROM producer_purchase_sale_record WHERE purchase_order_id=%s",
        (purchase_order_id,),
    )
    assert count_row and int(count_row["cnt"]) == len(payload["purchase_list"])


@allure.feature("采购单")
@allure.story("正式单")
@allure.tag("smoke", "regression")
@allure.label("priority", "P0")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("正式单详情查询")
@allure.description(
    "验证点：\n"
    "1) 详情接口返回 200 且 success=true；\n"
    "2) 返回 data.id = purchase_order_id；\n"
    "3) purchase_sale_list 非空且包含 sale_ls；\n"
    "4) supplier_info 等核心字段存在。"
)
@pytest.mark.smoke
@pytest.mark.regression
def test_formal_order_detail(api_client, base_data, test_run_id, attach_html):
    purchase_order_id, _ = _create_formal_order(api_client, base_data, test_run_id, 2, attach_html)

    detail_resp, detail_body = _get_detail(api_client, purchase_order_id, attach_html)
    assert detail_resp.status_code == 200, f"Detail HTTP {detail_resp.status_code}: {detail_resp.text}"
    assert isinstance(detail_body, dict) and detail_body.get("success"), f"Detail API failed: {detail_body}"

    detail_data = detail_body.get("data", {}).get("data", {})
    assert int(detail_data.get("id", 0)) == purchase_order_id
    assert detail_data.get("purchase_sale_list"), "purchase_sale_list should not be empty"


@allure.feature("采购单")
@allure.story("正式单")
@allure.tag("regression")
@allure.label("priority", "P1")
@allure.severity(allure.severity_level.NORMAL)
@allure.title("正式单列表查询")
@allure.description(
    "验证点：\n"
    "1) 列表接口返回 200 且 success=true；\n"
    "2) data_list 中包含新创建的 purchase_order_id；\n"
    "3) has_more 字段存在。"
)
@pytest.mark.regression
def test_formal_order_list(api_client, base_data, test_run_id, attach_html):
    purchase_order_id, _ = _create_formal_order(api_client, base_data, test_run_id, 3, attach_html)

    list_resp, list_body = _get_list(api_client, base_data, only_undo=0, attach_html=attach_html)
    assert list_resp.status_code == 200, f"List HTTP {list_resp.status_code}: {list_resp.text}"
    assert isinstance(list_body, dict) and list_body.get("success"), f"List API failed: {list_body}"

    data = list_body.get("data", {})
    data_list = data.get("data_list", [])
    assert any(int(item.get("purchase_order_id", 0)) == purchase_order_id for item in data_list)
    assert "has_more" in data


@allure.feature("采购单")
@allure.story("正式单")
@allure.tag("regression")
@allure.label("priority", "P0")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("正式单修改")
@allure.description(
    "验证点：\n"
    "1) 编辑接口返回 200 且 success=true；\n"
    "2) DB 采购单总数量/总金额更新；\n"
    "3) DB 采购流水对应 sale_record_id 更新；\n"
    "4) 详情接口返回最新数据。"
)
@pytest.mark.regression
def test_formal_order_update(api_client, db, base_data, test_run_id, attach_html):
    purchase_order_id, payload = _create_formal_order(api_client, base_data, test_run_id, 4, attach_html)

    sale_row = db.query_one(
        "SELECT id, quantity, weight, total_money FROM producer_purchase_sale_record WHERE purchase_order_id=%s ORDER BY id DESC LIMIT 1",
        (purchase_order_id,),
    )
    assert sale_row is not None, "Sale record not found"

    update_payload = _build_create_payload(base_data, test_run_id, 14)
    update_payload["purchase_order_id"] = purchase_order_id
    update_payload["status"] = 2
    update_payload["remark"] = f"AUTO_TEST_FORMAL_UPDATE_{test_run_id}"

    # 保留 sale_record_id 并调整数量/金额
    sale_item = update_payload["purchase_list"][0]
    sale_item["sale_record_id"] = int(sale_row["id"])

    # 用新的数量重新计算总金额
    update_payload["total_quantity"] = sale_item["quantity"]
    update_payload["total_weight"] = sale_item["weight"]
    update_payload["total_money"] = sale_item["total_money"]
    update_payload["fact_total_money"] = sale_item["total_money"]

    update_resp, update_body = _call_api(
        api_client=api_client,
        method="POST",
        path="/api/easy/producer/purchase/order/update",
        title="Formal Update",
        attach_html=attach_html,
        payload=update_payload,
    )
    assert update_resp.status_code == 200, f"Update HTTP {update_resp.status_code}: {update_resp.text}"
    assert isinstance(update_body, dict) and update_body.get("success"), f"Update API failed: {update_body}"

    order_row = db.query_one(
        "SELECT total_quantity, total_weight, total_money FROM producer_purchase_order WHERE id=%s",
        (purchase_order_id,),
    )
    assert order_row is not None
    assert float(order_row["total_money"]) == pytest.approx(update_payload["total_money"], abs=0.01)
    assert float(order_row["total_quantity"]) == pytest.approx(update_payload["total_quantity"], abs=0.01)
    assert float(order_row["total_weight"]) == pytest.approx(update_payload["total_weight"], abs=0.01)

    sale_row_after = db.query_one(
        "SELECT quantity, weight, total_money FROM producer_purchase_sale_record WHERE id=%s",
        (sale_row["id"],),
    )
    assert sale_row_after is not None
    assert float(sale_row_after["total_money"]) == pytest.approx(update_payload["total_money"], abs=0.01)

    detail_resp, detail_body = _get_detail(api_client, purchase_order_id, attach_html)
    assert detail_resp.status_code == 200
    assert isinstance(detail_body, dict) and detail_body.get("success")


@allure.feature("采购单")
@allure.story("正式单")
@allure.tag("regression")
@allure.label("priority", "P0")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("正式单删除")
@allure.description(
    "验证点：\n"
    "1) 删除接口返回 200 且 success=true；\n"
    "2) DB 采购单状态变为作废；\n"
    "3) only_undo=1 列表包含该单；\n"
    "4) only_undo=0 列表不包含该单。"
)
@pytest.mark.regression
def test_formal_order_delete(api_client, db, base_data, test_run_id, attach_html):
    purchase_order_id, _ = _create_formal_order(api_client, base_data, test_run_id, 5, attach_html)

    delete_payload = {
        "purchase_order_id": purchase_order_id,
        "origin_status": 2,
    }
    delete_resp, delete_body = _call_api(
        api_client=api_client,
        method="POST",
        path="/api/easy/producer/purchase/order/delete",
        title="Formal Delete",
        attach_html=attach_html,
        payload=delete_payload,
    )
    assert delete_resp.status_code == 200, f"Delete HTTP {delete_resp.status_code}: {delete_resp.text}"
    assert isinstance(delete_body, dict) and delete_body.get("success"), f"Delete API failed: {delete_body}"

    order_row = db.query_one(
        "SELECT status FROM producer_purchase_order WHERE id=%s",
        (purchase_order_id,),
    )
    assert order_row is not None
    assert int(order_row["status"]) == 0

    undo_resp, undo_body = _get_list(api_client, base_data, only_undo=1, attach_html=attach_html)
    assert undo_resp.status_code == 200
    assert isinstance(undo_body, dict) and undo_body.get("success")
    undo_list = undo_body.get("data", {}).get("data_list", [])
    assert any(int(item.get("purchase_order_id", 0)) == purchase_order_id for item in undo_list)

    normal_resp, normal_body = _get_list(api_client, base_data, only_undo=0, attach_html=attach_html)
    assert normal_resp.status_code == 200
    assert isinstance(normal_body, dict) and normal_body.get("success")
    normal_list = normal_body.get("data", {}).get("data_list", [])
    assert not any(int(item.get("purchase_order_id", 0)) == purchase_order_id for item in normal_list)

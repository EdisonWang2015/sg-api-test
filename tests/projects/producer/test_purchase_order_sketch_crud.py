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


def _build_create_payload(base_data: BaseData, test_run_id: str) -> dict:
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
        "create_date": date.today().strftime("%Y-%m-%d"),
        "producer_factory_id": base_data.producer_factory_id,
        "category_id": base_data.category_id,
        "supplier_id": base_data.supplier_id,
        "remark": f"AUTO_TEST_{test_run_id}",
        "goods_list": [
            {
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
        ],
        "basket_list": [],
        "fund_account_list": [],
        "erase_money": 0,
        "fact_total_money": None,
        "define_fields_ls": [],
        "local_order_id": f"AUTO_TEST_{test_run_id}",
    }


def _create_sketch_order(api_client: ApiClient, base_data: BaseData, test_run_id: str, attach_html) -> int:
    payload = _build_create_payload(base_data, test_run_id)
    _, body = _call_api(
        api_client=api_client,
        method="POST",
        path="/api/producer/pad/purchase_order/sketch/create",
        title="Create Sketch",
        attach_html=attach_html,
        payload=payload,
    )
    assert isinstance(body, dict) and body.get("success") is True
    return int(body["data"]["purchase_order_id"])


def _list_sketch_orders(api_client: ApiClient, base_data: BaseData, attach_html):
    params = {
        "producer_factory_id": base_data.producer_factory_id,
        "from_date": date.today().strftime("%Y-%m-%d"),
        "to_date": date.today().strftime("%Y-%m-%d"),
        "supplier_ids": "",
        "goods_ids": "",
        "creator_ids": "",
        "page": 0,
        "page_size": 100,
    }
    _, body = _call_api(
        api_client=api_client,
        method="GET",
        path="/api/producer/pad/purchase_order/sketch/list",
        title="Sketch List",
        attach_html=attach_html,
        params=params,
    )
    assert isinstance(body, dict) and body.get("success") is True
    return body.get("data", {}).get("order_ls", [])


def _get_pad_detail(api_client: ApiClient, purchase_order_id: int, attach_html):
    _, body = _call_api(
        api_client=api_client,
        method="GET",
        path="/api/producer/pad/purchase_order/detail",
        title="Pad Detail",
        attach_html=attach_html,
        params={"purchase_order_id": purchase_order_id},
    )
    assert isinstance(body, dict) and body.get("success") is True
    return body.get("data", {})


@allure.feature("采购单")
@allure.story("草稿单")
@allure.tag("smoke", "regression")
@allure.label("priority", "P0")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("草稿单创建")
@allure.description("验证草稿单创建接口返回成功并返回 purchase_order_id。")
@pytest.mark.smoke
@pytest.mark.regression

def test_sketch_create(api_client, base_data, test_run_id, attach_html):
    _create_sketch_order(api_client, base_data, test_run_id, attach_html)


@allure.feature("采购单")
@allure.story("草稿单")
@allure.tag("smoke", "regression")
@allure.label("priority", "P0")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("草稿单列表")
@allure.description("验证草稿单列表包含新创建的草稿单，且记录含 quantity_cal_text。")
@pytest.mark.smoke
@pytest.mark.regression

def test_sketch_list_contains_created(api_client, base_data, test_run_id, attach_html):
    purchase_order_id = _create_sketch_order(api_client, base_data, test_run_id, attach_html)
    order_ls = _list_sketch_orders(api_client, base_data, attach_html)
    order_ids = [o.get("id") for o in order_ls]
    assert purchase_order_id in order_ids
    target_order = next(o for o in order_ls if o.get("id") == purchase_order_id)
    record_list = target_order.get("record_list", [])
    assert record_list
    assert "quantity_cal_text" in record_list[0]


@allure.feature("采购单")
@allure.story("草稿单")
@allure.tag("smoke", "regression")
@allure.label("priority", "P0")
@allure.severity(allure.severity_level.CRITICAL)
@allure.title("草稿单详情（Pad）")
@allure.description("验证平板端草稿单详情接口返回成功且包含 goods_list。")
@pytest.mark.smoke
@pytest.mark.regression

def test_sketch_detail_pad(api_client, base_data, test_run_id, attach_html):
    purchase_order_id = _create_sketch_order(api_client, base_data, test_run_id, attach_html)
    detail_data = _get_pad_detail(api_client, purchase_order_id, attach_html)
    assert int(detail_data.get("id", 0)) == purchase_order_id
    goods_list = detail_data.get("goods_list", [])
    assert goods_list


@allure.feature("采购单")
@allure.story("草稿单")
@allure.tag("regression")
@allure.label("priority", "P1")
@allure.severity(allure.severity_level.NORMAL)
@allure.title("草稿单更新")
@allure.description("验证草稿单更新后，详情中的 remark 和数量发生变化。")
@pytest.mark.regression

def test_sketch_update(api_client, base_data, test_run_id, attach_html):
    purchase_order_id = _create_sketch_order(api_client, base_data, test_run_id, attach_html)
    detail_data = _get_pad_detail(api_client, purchase_order_id, attach_html)
    goods_list = detail_data.get("goods_list", [])
    assert goods_list

    first_goods = goods_list[0]
    sale_record_id = first_goods.get("id", 0)
    fact_price = float(first_goods.get("fact_price", 0))
    discount_money = float(first_goods.get("discount_money", 0))
    deduct_weight = float(first_goods.get("deduct_weight", 0))
    tare_weight = float(first_goods.get("tare_weight", 0))

    if base_data.sale_unit_measure_type == 2:
        new_weight = float(first_goods.get("weight", 0)) + 1
        new_quantity = float(first_goods.get("quantity", 0))
        storage = new_weight
        gross_weight = tare_weight + new_weight + deduct_weight
    else:
        new_quantity = float(first_goods.get("quantity", 0)) + 1
        new_weight = float(first_goods.get("weight", 0))
        storage = new_quantity
        gross_weight = float(first_goods.get("gross_weight", 0))

    new_total_money = storage * fact_price - discount_money

    handle_supplier_info = (
        detail_data.get("handler_supplier_info")
        or detail_data.get("handle_supplier_info")
        or {}
    )
    handle_supplier_id = handle_supplier_info.get("id", 0)

    update_payload = {
        "purchase_order_id": purchase_order_id,
        "create_date": detail_data.get("create_date"),
        "producer_factory_id": detail_data.get("producer_factory_id"),
        "category_id": base_data.category_id,
        "supplier_id": base_data.supplier_id,
        "remark": f"AUTO_TEST_{test_run_id}_UPDATED",
        "remark_img": "",
        "status": 1,
        "goods_list": [
            {
                "sale_record_id": sale_record_id,
                "goods_id": first_goods.get("goods_id"),
                "sale_unit_id": first_goods.get("sale_unit_id"),
                "quantity": new_quantity,
                "weight": new_weight,
                "gross_weight": gross_weight,
                "tare_weight": tare_weight,
                "basket_fact_weight": first_goods.get("basket_fact_weight", 0),
                "basket_tare_weight": first_goods.get("basket_tare_weight", 0),
                "other_tare_weight": first_goods.get("other_tare_weight", 0),
                "fact_price": fact_price,
                "total_money": new_total_money,
                "discount_money": discount_money,
                "sales_deposit_money": first_goods.get("sales_deposit_money", 0),
                "basket_id": first_goods.get("basket_id", 0),
                "set_change_total": 0,
                "deduct_weight": deduct_weight,
                "deduct_mode": first_goods.get("deduct_mode", -1),
                "deduct_factor": first_goods.get("deduct_factor", 0),
                "quantity_cal_text": "1+1+1",
                "quality_id": first_goods.get("quality_id", 0),
            }
        ],
        "basket_list": [],
        "fund_account_list": [],
        "erase_money": 0,
        "fact_total_money": new_total_money,
        "auto_stockin": False,
        "driver_realname": detail_data.get("driver_realname", ""),
        "handle_supplier_id": handle_supplier_id,
        "purchase_user_name": detail_data.get("purchase_user_name", ""),
        "purchase_name": detail_data.get("purchase_name", ""),
        "quality_inspector_name": detail_data.get("quality_inspector_name", ""),
        "car_num": detail_data.get("car_num", ""),
        "address": detail_data.get("address", ""),
        "lng": detail_data.get("lng", ""),
        "lat": detail_data.get("lat", ""),
        "define_fields_ls": [],
    }

    _, update_body = _call_api(
        api_client=api_client,
        method="POST",
        path="/api/producer/pad/purchase_order/update",
        title="Update Sketch",
        attach_html=attach_html,
        payload=update_payload,
    )
    assert isinstance(update_body, dict) and update_body.get("success") is True

    detail_data_2 = _get_pad_detail(api_client, purchase_order_id, attach_html)
    assert detail_data_2.get("remark") == f"AUTO_TEST_{test_run_id}_UPDATED"
    updated_goods = detail_data_2.get("goods_list", [])[0]
    if base_data.sale_unit_measure_type == 2:
        assert float(updated_goods.get("weight", 0)) == new_weight
    else:
        assert float(updated_goods.get("quantity", 0)) == new_quantity


@allure.feature("采购单")
@allure.story("草稿单")
@allure.tag("regression")
@allure.label("priority", "P1")
@allure.severity(allure.severity_level.NORMAL)
@allure.title("草稿单删除")
@allure.description("验证草稿单删除成功后，草稿单列表不再包含该单。")
@pytest.mark.regression

def test_sketch_delete(api_client, base_data, test_run_id, attach_html):
    purchase_order_id = _create_sketch_order(api_client, base_data, test_run_id, attach_html)

    delete_payload = {
        "purchase_order_id": purchase_order_id,
        "origin_status": 1,
        "is_print": 0,
        "num": "",
        "shop_id": 0,
    }
    _, delete_body = _call_api(
        api_client=api_client,
        method="POST",
        path="/api/producer/pad/purchase_order/delete",
        title="Delete Sketch",
        attach_html=attach_html,
        payload=delete_payload,
    )
    assert isinstance(delete_body, dict) and delete_body.get("success") is True

    order_ls_after_del = _list_sketch_orders(api_client, base_data, attach_html)
    order_ids_after_del = [o.get("id") for o in order_ls_after_del]
    assert purchase_order_id not in order_ids_after_del


@allure.feature("采购单")
@allure.story("草稿单")
@allure.tag("regression")
@allure.label("priority", "P1")
@allure.severity(allure.severity_level.NORMAL)
@allure.title("删除草稿单列表")
@allure.description("验证删除草稿单列表包含已删除草稿单。")
@pytest.mark.regression

def test_sketch_deleted_list(api_client, base_data, test_run_id, attach_html):
    purchase_order_id = _create_sketch_order(api_client, base_data, test_run_id, attach_html)

    delete_payload = {
        "purchase_order_id": purchase_order_id,
        "origin_status": 1,
        "is_print": 0,
        "num": "",
        "shop_id": 0,
    }
    _call_api(
        api_client=api_client,
        method="POST",
        path="/api/producer/pad/purchase_order/delete",
        title="Delete Sketch",
        attach_html=attach_html,
        payload=delete_payload,
    )

    _, deleted_list_body = _call_api(
        api_client=api_client,
        method="GET",
        path="/api/producer/pad/delete/purchase_order/list",
        title="Deleted Sketch List",
        attach_html=attach_html,
        params={"producer_factory_id": base_data.producer_factory_id},
    )
    deleted_list = deleted_list_body.get("data", [])
    deleted_ids = [item.get("id") for item in deleted_list]
    assert purchase_order_id in deleted_ids


@allure.feature("采购单")
@allure.story("草稿单")
@allure.tag("regression")
@allure.label("priority", "P1")
@allure.severity(allure.severity_level.NORMAL)
@allure.title("草稿单恢复")
@allure.description("验证删除后恢复草稿单，草稿单列表重新包含该单。")
@pytest.mark.regression

def test_sketch_revert(api_client, base_data, test_run_id, attach_html):
    purchase_order_id = _create_sketch_order(api_client, base_data, test_run_id, attach_html)

    delete_payload = {
        "purchase_order_id": purchase_order_id,
        "origin_status": 1,
        "is_print": 0,
        "num": "",
        "shop_id": 0,
    }
    _call_api(
        api_client=api_client,
        method="POST",
        path="/api/producer/pad/purchase_order/delete",
        title="Delete Sketch",
        attach_html=attach_html,
        payload=delete_payload,
    )

    _, revert_body = _call_api(
        api_client=api_client,
        method="POST",
        path="/api/producer/pad/delete/purchase_order/revert",
        title="Revert Sketch",
        attach_html=attach_html,
        payload={"purchase_order_id": purchase_order_id},
    )
    assert isinstance(revert_body, dict) and revert_body.get("success") is True

    order_ls_after_revert = _list_sketch_orders(api_client, base_data, attach_html)
    order_ids_after_revert = [o.get("id") for o in order_ls_after_revert]
    assert purchase_order_id in order_ids_after_revert

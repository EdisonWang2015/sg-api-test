-- 基础数据（如已存在则跳过）

-- goods_category
INSERT INTO goods_category (category_name, label_type, second_label_type, img_url, priority, producer_status)
SELECT {{CATEGORY_NAME}}, 7, 21, '', 1000, 1
WHERE NOT EXISTS (
  SELECT 1 FROM goods_category WHERE category_name={{CATEGORY_NAME}} LIMIT 1
);

-- shop_goods_category
INSERT INTO shop_goods_category (shop_id, goods_category_id)
SELECT {{SHOP_ID}}, id FROM goods_category
WHERE category_name={{CATEGORY_NAME}}
  AND NOT EXISTS (
    SELECT 1 FROM shop_goods_category WHERE shop_id={{SHOP_ID}} AND goods_category_id=id
  );

-- goods_group
INSERT INTO goods_group (shop_id, name, intro, status, priority, group_type)
SELECT {{SHOP_ID}}, {{GROUP_NAME}}, '', 0, 0, 0
WHERE NOT EXISTS (
  SELECT 1 FROM goods_group WHERE shop_id={{SHOP_ID}} AND name={{GROUP_NAME}} LIMIT 1
);

-- goods
INSERT INTO goods (
  shop_id, group_id, name, img_url, unit, unit_scene, unit_type_no, price, price_type,
  commission, commission_type, edit_commission, deposit, edit_deposit, can_retail, storage_notice,
  storage_unit, purchase_unit, active, cost_price_quantity, cost_price_weight, shop_supplier_id,
  storage, storage_num, operater_id, supply_type, goods_type, name_acronym, production_place,
  specification, brand, commodity_code, master_goods_id, is_master, has_stockin, station_goods_id,
  unclearing_money, brands_id, brands_goods_id, customer_price_status, sale_select_batch,
  goods_category_id, locked_quantity, locked_weight, storage_new, tare_weight, bottom_storage,
  locked_bottom_storage, commodity_id
)
SELECT
  {{SHOP_ID}},
  (SELECT id FROM goods_group WHERE shop_id={{SHOP_ID}} AND name={{GROUP_NAME}} LIMIT 1),
  {{GOODS_NAME}},
  '',
  1, -1, 1, 0, 2,
  0, 1, 1, 0, 1, 0, 0,
  1, 1, 1, 0, 0, 0,
  0, 0, 0, 0, 6, '', '',
  '', '', '', 0, 0, 0, 0,
  0, 0, 0, 1, 0,
  (SELECT id FROM goods_category WHERE category_name={{CATEGORY_NAME}} LIMIT 1),
  0, 0, 0, 0, 0,
  0, 0
WHERE NOT EXISTS (
  SELECT 1 FROM goods WHERE shop_id={{SHOP_ID}} AND name={{GOODS_NAME}} AND active=1 LIMIT 1
);

-- ensure goods type is MATERIAL(6) for test goods
UPDATE goods
SET goods_type=6
WHERE shop_id={{SHOP_ID}} AND name={{GOODS_NAME}} AND active=1;

-- goods_unit_info (sale unit)
INSERT INTO goods_unit_info (
  goods_id, unit_type_no, measure_type, level, standard_price, lowest_price, factor,
  reference_unit_id, length, width, height, gross_weight, net_weight, is_sale_unit, price_type,
  weight_type, is_commission_unit, is_storage_unit, is_purchase_unit, commodity_code
)
SELECT
  (SELECT id FROM goods WHERE shop_id={{SHOP_ID}} AND name={{GOODS_NAME}} AND active=1 LIMIT 1),
  1, 1, 1, 0, 0, 1,
  NULL, NULL, NULL, NULL, NULL, NULL, 2, 2,
  0, 0, 1, 2, ''
WHERE NOT EXISTS (
  SELECT 1 FROM goods_unit_info
  WHERE goods_id=(SELECT id FROM goods WHERE shop_id={{SHOP_ID}} AND name={{GOODS_NAME}} AND active=1 LIMIT 1)
    AND is_sale_unit IN (1,2)
  LIMIT 1
);

-- goods_specs (采收规格)
INSERT INTO goods_specs (
  shop_id, goods_category_id, goods_name, goods_type
)
SELECT
  {{SHOP_ID}},
  (SELECT id FROM goods_category WHERE category_name={{CATEGORY_NAME}} LIMIT 1),
  {{GOODS_NAME}},
  6
WHERE NOT EXISTS (
  SELECT 1 FROM goods_specs WHERE shop_id={{SHOP_ID}} AND goods_name={{GOODS_NAME}} LIMIT 1
);

-- goods_specs_info (采收规格明细)
INSERT INTO goods_specs_info (
  goods_id, goods_specs_id, specs_name, status, priority, is_separate,
  separate_price, storage_notice, min_storage, max_storage
)
SELECT
  (SELECT id FROM goods WHERE shop_id={{SHOP_ID}} AND name={{GOODS_NAME}} AND active=1 LIMIT 1),
  (SELECT id FROM goods_specs WHERE shop_id={{SHOP_ID}} AND goods_name={{GOODS_NAME}} LIMIT 1),
  '', 0, 0, 0,
  0, 0, 0, 0
WHERE NOT EXISTS (
  SELECT 1 FROM goods_specs_info
  WHERE goods_id=(SELECT id FROM goods WHERE shop_id={{SHOP_ID}} AND name={{GOODS_NAME}} AND active=1 LIMIT 1)
  LIMIT 1
);

-- producer_factory
INSERT INTO producer_factory (
  shop_id, status, operator_id, name, province_code, city_code, county_code, address, lng, lat, other_info
)
SELECT {{SHOP_ID}}, 1, 0, {{FACTORY_NAME}}, 0, 0, 0, '', '', '', '{}'
WHERE NOT EXISTS (
  SELECT 1 FROM producer_factory WHERE shop_id={{SHOP_ID}} AND name={{FACTORY_NAME}} AND status=1 LIMIT 1
);

-- subwarehouse (加工区)
INSERT INTO subwarehouse (
  shop_id, status, name, is_default, other_info, level, responsible_person_name, responsible_person_phone
)
SELECT {{SHOP_ID}}, 1, '加工区', 1, '{}', 0, '', ''
WHERE NOT EXISTS (
  SELECT 1 FROM subwarehouse WHERE shop_id={{SHOP_ID}} AND name='加工区' AND is_default=1 LIMIT 1
);

-- factory_warehouse_link (加工厂与加工区关联)
INSERT INTO factory_warehouse_link (
  producer_factory_id, sub_warehouse_id, status
)
SELECT
  (SELECT id FROM producer_factory WHERE shop_id={{SHOP_ID}} AND name={{FACTORY_NAME}} AND status=1 LIMIT 1),
  (SELECT id FROM subwarehouse WHERE shop_id={{SHOP_ID}} AND name='加工区' AND is_default=1 ORDER BY id DESC LIMIT 1),
  1
WHERE NOT EXISTS (
  SELECT 1 FROM factory_warehouse_link
  WHERE producer_factory_id=(SELECT id FROM producer_factory WHERE shop_id={{SHOP_ID}} AND name={{FACTORY_NAME}} AND status=1 LIMIT 1)
    AND sub_warehouse_id=(SELECT id FROM subwarehouse WHERE shop_id={{SHOP_ID}} AND name='加工区' AND is_default=1 ORDER BY id DESC LIMIT 1)
  LIMIT 1
);

-- factory_goods_category
INSERT INTO factory_goods_category (shop_id, producer_factory_id, goods_category_id, status)
SELECT {{SHOP_ID}},
  (SELECT id FROM producer_factory WHERE shop_id={{SHOP_ID}} AND name={{FACTORY_NAME}} AND status=1 LIMIT 1),
  (SELECT id FROM goods_category WHERE category_name={{CATEGORY_NAME}} LIMIT 1),
  1
WHERE NOT EXISTS (
  SELECT 1 FROM factory_goods_category
  WHERE shop_id={{SHOP_ID}}
    AND producer_factory_id=(SELECT id FROM producer_factory WHERE shop_id={{SHOP_ID}} AND name={{FACTORY_NAME}} AND status=1 LIMIT 1)
    AND goods_category_id=(SELECT id FROM goods_category WHERE category_name={{CATEGORY_NAME}} LIMIT 1)
  LIMIT 1
);

-- producer_purchase_supplier
INSERT INTO producer_purchase_supplier (
  shop_id, status, farmer_type, supply_type, supplier_name, bear_name, phone,
  fund_account_name, fund_account_img, remark, remark_img, acreage_area, clearing_money,
  un_clearing_sales_money, un_clearing_fee, deposit_money, other_info, num,
  purchase_money, pre_balance_money
)
SELECT {{SHOP_ID}}, 1, 0, 0, {{SUPPLIER_NAME}}, '', '', '', '', '', '', 0,
  0, 0, 0, 0, '{}', 0, 0, 0
WHERE NOT EXISTS (
  SELECT 1 FROM producer_purchase_supplier
  WHERE shop_id={{SHOP_ID}} AND supplier_name={{SUPPLIER_NAME}} AND status=1
  LIMIT 1
);

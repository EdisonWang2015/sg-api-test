# sg-api-test

接口自动化测试（基于 pytest，独立项目，混合模式 Demo）

## 功能
- 基础数据：使用 `src/seed_base.sql` 固化（若已存在则跳过）
- 场景数据：通过 API 创建采购单草稿
- 用例数据：可选清理（默认不清理）

## 环境准备
1. 安装依赖
```bash
cd /Users/senguoyun/Documents/sg-api-test
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. 配置环境变量
- 复制 `.env.example` 为 `.env`
- 更新 `API_COOKIE`（cookie 过期时需刷新）
- 可选：若 cookie 无 `sp_id`，请手动填写 `SHOP_ID`

## 运行
全量执行：
```bash
.venv/bin/python -m pytest -q
```

只跑产地项目（producer）：
```bash
PROJECT=producer .venv/bin/python -m pytest -q
```

只跑批发项目（pf）：
```bash
PROJECT=pf .venv/bin/python -m pytest -q
```

也可以使用参数：
```bash
.venv/bin/python -m pytest -q --project=producer
```

## 报告
默认生成 HTML 报告：
`/Users/senguoyun/Documents/sg-api-test/reports/report.html`

Allure 结果输出目录：
`/Users/senguoyun/Documents/sg-api-test/reports/allure-results`

如本机安装了 Allure CLI，可执行：
```bash
allure serve /Users/senguoyun/Documents/sg-api-test/reports/allure-results
```

已启动的 Allure 服务访问地址（本次固定端口）：
`http://127.0.0.1:39999`

默认每次 pytest 结束后会自动重启 Allure 服务并打开最新报告。
如需关闭自动打开，请设置：
`AUTO_OPEN_ALLURE=0`

## 钉钉机器人通知（内网）
当配置了钉钉机器人后，pytest 结束会自动发送报告摘要与链接到群里。

必填环境变量：
- `DINGTALK_WEBHOOK`：钉钉机器人 Webhook 地址
- `DINGTALK_KEYWORD`：机器人安全设置里的关键词（消息必须包含）

内网可访问链接建议配置：
- `ALLURE_SERVER_HOST=0.0.0.0`（监听所有网卡）
- `ALLURE_PUBLISH_HOST=<内网IP>`（消息里展示的访问地址）
- `ALLURE_SERVER_PORT=39999`（默认端口，可改）

若你已有独立的 Allure 报告站点，可直接设置：
- `ALLURE_REPORT_URL=<报告URL>`

## 说明
- 当前 Demo 覆盖接口：`POST /api/producer/pad/purchase_order/sketch/create`
- 默认会执行 `src/seed_base.sql`，若不希望执行可设置 `SEED_BEFORE_TEST=0`
- 如需测试后清理订单数据，设置 `CLEANUP_AFTER_TEST=1`

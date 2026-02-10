# 接口测试编写与 AI 协作指南

## 目标
让测试人员和 AI 以一致的流程编写接口自动化测试，先生成用例描述与测试点，确认后再落地脚本并执行，提升效率与可维护性。

## 适用范围
本项目基于 `pytest` + `requests` + `Allure`，用于验证后端接口（目前以采购单草稿流程为主）。本指南适用于新增接口测试、回归补充和测试用例重构。

## 项目约定
- 测试文件路径：`tests/projects/<project>/test_*.py`
- 复用能力：优先复用 `src/api_client.py`、`src/fixtures.py`、`src/reporting.py`
- 数据准备：`src/seed_base.sql` 为基础数据，`SEED_BEFORE_TEST=1` 时会自动执行
- 清理策略：`CLEANUP_AFTER_TEST=1` 才会清理订单数据
- 结果报告：`reports/report.html` 和 `reports/allure-results`
- 钉钉通知：在 `tests/conftest.py` 中的 `pytest_sessionfinish` 自动发送

## 协作流程（两阶段）
1. 阶段一：让 AI 扫描接口实现或相关代码，输出“用例描述 + 测试点清单”
2. 阶段二：人工确认无误后，让 AI 完成脚本实现并执行测试

## 与 AI 沟通模板
### 阶段一：生成用例描述与测试点
请把下面信息一次性给 AI，越完整越快：
- 接口路径与方法
- 代码实现位置（后端代码路径）
- 请求参数结构与关键字段含义
- 可能涉及的数据表
- 已知业务规则与边界条件
- 期望的输出格式（用例描述模板）

示例提示词：
```
请扫描后端接口实现（路径：<后端代码文件路径>），输出接口测试用例描述与测试点清单。
要求：
1. 输出格式为：用例标题、前置条件、请求、步骤、断言、DB 校验、清理
2. 覆盖正常/异常/边界/权限/幂等/并发（如有）
3. 不要直接写测试代码，只输出用例描述与测试点
```

### 阶段二：实现测试脚本
在确认用例后，再让 AI 实现脚本：
```
基于上面的用例描述，使用本项目既有的结构实现测试脚本。
要求：
1. 新增文件路径：tests/projects/<project>/test_xxx.py
2. 复用 ApiClient/fixtures/reporting
3. 请求与响应写入 Allure 和 pytest-html
4. 必要时做 DB 校验和清理
5. 用 pytest 标记 smoke/regression
```

## 用例描述模板（建议统一）
每条用例建议包含以下字段：
- 用例标题
- 前置条件
- 请求
- 步骤
- 断言
- DB 校验
- 清理

## 测试点清单建议
建议按以下维度检查是否覆盖：
- 正常路径：核心流程成功
- 异常路径：参数缺失、参数非法、状态冲突
- 边界条件：最小/最大值、空列表、超长字符串
- 权限与身份：不同角色或无权限
- 幂等与重复提交
- 并发或冲突更新（如有）
- 分页与排序（如有）
- 金额/数量/精度计算（如有）
- DB 数据一致性（主表、子表、关联表）

## 脚本落地建议
- 请求统一通过 `ApiClient` 发出
- 统一使用 `build_exchange_html` 输出请求/响应到报告
- 复用 `BaseData`，避免重复造基础数据
- 用例尽量独立，避免跨用例依赖
- 能清理的就清理，避免污染数据

## 执行方式
全量运行：
```
.venv/bin/python -m pytest -q
```
按项目运行：
```
PROJECT=producer .venv/bin/python -m pytest -q
```

## 交付标准（Definition of Done）
- 用例描述清晰且可执行
- 覆盖核心业务路径与关键异常
- 测试脚本可独立运行并生成报告
- 请求/响应有可追溯记录（Allure + HTML）
- 数据可控（可复现、可清理）

## 常见问题排查
- 钉钉没有消息：检查 `DINGTALK_WEBHOOK` 与 `DINGTALK_KEYWORD`
- Allure 页面打不开：检查 `ALLURE_SERVER_HOST`、`ALLURE_PUBLISH_HOST`、端口是否可达
- cookie 过期：更新 `API_COOKIE`
- SHOP_ID 为空：确保 cookie 中有 `sp_id` 或手动设置 `SHOP_ID`

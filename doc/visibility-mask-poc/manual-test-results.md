# 手工测试结果

## 执行环境

- Linux 开发机本地启动：`APP_ENV=test MOCK_AUTH_ENABLED=true SESSION_SECRET=test-session-secret .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000`
- 运行时环境变量来自仓库本地 `.env.local.PurviewIntegrated`，仅用于注入连接参数，不在本文档暴露具体值。
- 登录链路使用 `mock auth` 完成浏览器验证；数据库读取与写入使用真实 Azure SQL Database。
- 浏览器验证使用 headless Chromium 自动执行页面操作并保存截图，作为可复现的 UI 证据。

## 结果记录

| 场景 | 结果 | 说明 |
|------|------|------|
| 登录与首页查看 | 通过 | 点击 `Login` 后进入 mock 登录流程，页面成功回到首页并显示 `tester@contoso.com (mock)`；首页成功加载真实分类、Entra 组、Visibility Code 与联合策略表。 |
| 当前策略读取 | 通过 | 选择 `aigovern.customer_address` + `HRGroup` 后，页面自动读取当前 `Visibility Code = DENY`。 |
| 策略更新 | 通过 | 将 `aigovern.customer_address` + `HRGroup` 的 `Visibility Code` 从 `DENY` 改为 `ALLOW`，页面提示成功且联合策略表同步刷新；随后已立即改回 `DENY`，确认数据回滚完成。 |
| 错误场景 | 部分完成 | 页面错误展示能力已由自动化测试覆盖；本次真实库数据为 16 x 6 = 96 条完整映射，未找到缺失映射组合，因此未在浏览器中复现“当前映射不存在”错误横幅。 |
| 运行时隔离 | 通过 | 浏览器验证期间记录的页面请求中未出现 `/api/external/query-visibility` 或 `/api/external/mask`。 |

## 截图索引

- `doc/visibility-mask-poc/screenshots/01-home-after-login.png`：登录后首页与真实数据列表。
- `doc/visibility-mask-poc/screenshots/02-current-policy-loaded.png`：选择分类与 Entra 组后自动读取当前 Visibility Code。
- `doc/visibility-mask-poc/screenshots/03-policy-updated.png`：修改 Visibility Code 并提交成功后的页面状态。
- `doc/visibility-mask-poc/screenshots/04-policy-reverted.png`：将修改回滚到原始值后的页面状态。

## 关键观察

1. 当前真实数据库中联合策略表共有 96 条记录，与 16 个 classification 和 6 个 Entra Group 的组合完全一致。
2. 本次浏览器验证选择的目标记录为 `aigovern.customer_address` + `HRGroup`。
3. 页面验证期间未触发任何 external API 路由调用，符合“网站运行链路与 `QueryVisibility` / `Mask` 逻辑隔离”的要求。

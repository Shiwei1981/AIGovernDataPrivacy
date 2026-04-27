# 自动化测试证据

## 目标范围

- 网站 own backend APIs
- `POST /api/external/query-visibility`
- `POST /api/external/mask`
- 运行时隔离与策略更新集成流

## 当前状态

已执行自动化测试并记录如下。

## 执行命令

```bash
cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy
. .venv/bin/activate
APP_ENV=test SESSION_SECRET='test-session-secret' MOCK_AUTH_ENABLED=true pytest tests/website tests/external_api tests/integration -q
```

```bash
cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy
. .venv/bin/activate
APP_ENV=test SESSION_SECRET='test-session-secret' MOCK_AUTH_ENABLED=true bash scripts/dev/run-tests.sh
```

## 结果

- pytest 结果：**29 passed**
- 覆盖内容：
  - 网站登录 / callback / session API
  - 网站 bootstrap API
  - 前端可见错误态对应的后端失败响应
  - 当前策略读取与策略更新 API
  - `POST /api/external/query-visibility`
  - `POST /api/external/mask`
  - QueryVisibility / Mask 集成流
  - 网站运行时与 external APIs 隔离验证
  - 运行时配置与 session cookie 安全行为

## 补充的真实运行验证

- 本地使用 bash 启动服务后，已完成浏览器侧主流程验证并生成截图：
  - `01-home-after-login.png`
  - `02-current-policy-loaded.png`
  - `03-policy-updated.png`
  - `04-policy-reverted.png`
- 真实数据库验证结果：
  - 首页 bootstrap 成功读取真实 `classification`、`entra_group_name`、`visibility_code` 与联合策略数据；
  - 网站策略更新成功写回数据库，并已在同次验证中改回原始值；
  - 运行中的 `POST /api/external/mask` 可正常返回 `MaskOutput`，证明服务启动后 external API 路由可用。

## 当前遗留项

- Azure CLI 环境变量脚本仍未在真实 Azure 目标资源上执行写入验证；当前仅完成脚本实现与语法检查。

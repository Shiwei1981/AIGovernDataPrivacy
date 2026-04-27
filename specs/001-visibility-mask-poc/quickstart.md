# 快速启动：AIGovernDataPrivacy POC 双界面数据可见性与掩码治理

## 1. 目标

本文档定义实现阶段的 Linux 开发机启动、自动化测试、手工验证证据与 Azure Web App 部署验证的标准路径。所有命令均以仓库根目录 `/home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy` 为起点。

## 2. 前置条件

- Linux 开发/测试环境
- Python 3.12
- Azure CLI（用于部署与环境变量设置）
- 可访问 Entra ID、Purview API、Azure SQL Database 的网络环境
- 已准备运行时环境变量，但 secret value 不进入仓库

## 3. 必需环境变量

最小集合如下，实际实现可在此基础上增加 endpoint / tenant / callback 相关变量：

- `PROD_AZURE_CLIENT_ID`
- `PROD_AZURE_CLIENT_SECRET`
- `SQL_SERVER`
- `SQL_DATABASE`
- `MOCK_AUTH_ENABLED`（默认 `False`，自动化测试可设为 `True`）
- `AZURE_TENANT_ID`
- `OIDC_AUTHORITY_URL`
- `AZURE_CLIENT_REDIRECT_URI_TEST` / `AZURE_CLIENT_REDIRECT_URI_PRODUCTION`
- `OIDC_CALLBACK_URL_TEST` / `OIDC_CALLBACK_URL_PROD`
- `PURVIEW_ACCOUNT_NAME` 或等价 Purview endpoint 变量

`OIDC_AUTHORITY_URL` 推荐填写 `https://login.microsoftonline.com/<tenant-id>`；实现层会自动规范化到 Entra ID 的 `/oauth2/v2.0/*` 端点。

## 4. Linux 本地开发启动

### 4.1 从仓库根目录安装依赖

```bash
cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
export SESSION_SECRET='set-a-local-session-secret'
```

### 4.2 从仓库根目录启动应用

```bash
cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy
export SESSION_SECRET='set-a-local-session-secret'
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### 4.3 本地访问

- 网站首页：`http://127.0.0.1:8000/`
- External API OpenAPI：`http://127.0.0.1:8000/docs`
- Website own backend APIs 应与外部 API 分离路由前缀，例如 `/api/web/*`

## 5. 自动化测试

自动化测试只覆盖网站 own backend APIs 与两个 external APIs；网站 UI 页面改为手工验证。

```bash
cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy
source .venv/bin/activate
APP_ENV=test SESSION_SECRET='test-session-secret' MOCK_AUTH_ENABLED=true bash scripts/dev/run-tests.sh
```

建议补充的目标测试组：

- `tests/website/`：登录后网站 own backend APIs、初始化数据、策略更新、错误处理
- `tests/external_api/`：`QueryVisibility`、`Mask`
- `tests/integration/`：网站与数据访问分层、路由隔离、配置校验

## 6. 手工验证与中文证据

网站页面与关键 UI 流程的验证必须在 `doc/visibility-mask-poc/` 下沉淀可复现中文证据，建议最少包括：

- `doc/visibility-mask-poc/manual-test-cases.md`
- `doc/visibility-mask-poc/manual-test-results.md`
- `doc/visibility-mask-poc/screenshots/`
- `doc/visibility-mask-poc/db-metadata-validation.md`
- `doc/visibility-mask-poc/deployment-verification.md`

建议手工验证流：

1. 登录网站；
2. 查看分类列表、Entra 组列表、联合策略表；
3. 选择分类与组，读取当前 visibility code；
4. 修改 visibility code 并提交；
5. 刷新表格确认仅目标策略变化；
6. 验证 UI 错误提示；
7. 确认网站运行流未调用 `QueryVisibility` / `Mask`。

## 7. 真实数据库元数据复核

在任何最终 SQL 进入代码或文档前，必须先完成 live DB metadata 复核。建议将结果记录到：

- `doc/visibility-mask-poc/db-metadata-validation.md`

复核重点：

- 六张基线表是否存在；
- 字段名、数据类型、可空性；
- 带连字符列名是否与当前 baseline 完全一致；
- 键关系与查询可行性。

## 8. Azure Web App 部署与 HTTPS

### 8.1 部署原则

- 单一 Azure Web App for Linux
- 同一 FastAPI 应用提供静态资源和所有 API
- 对外 HTTPS 使用 Azure Web App 平台证书 / 平台 TLS 终止能力
- 不新增 Key Vault 证书集成

### 8.2 环境变量设置脚本

实现阶段必须交付：

- `scripts/azure/set-webapp-env.sh`

该脚本负责通过 Azure CLI 对目标 Web App 批量写入 App Settings。

### 8.3 建议验证命令

```bash
cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy
bash scripts/azure/set-webapp-env.sh
```

```bash
az webapp config appsettings list \
  --resource-group <resource-group> \
  --name <webapp-name>
```

## 9. 发布后最小验收

- HTTPS 可访问网站首页；
- 网站可完成 Entra ID 登录；
- 网站 own backend APIs 正常工作；
- `QueryVisibility` 与 `Mask` 可独立调用；
- 自动化测试通过；
- `doc/visibility-mask-poc/` 中文证据齐全。

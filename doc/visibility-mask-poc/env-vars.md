# 环境变量契约说明

## 复用的既有变量名

以下变量名已沿用现有 `.env.local.PurviewIntegrated` 命名习惯：

- `APP_ENV`
- `LOG_LEVEL`
- `MOCK_AUTH_ENABLED`
- `TEST_AUTH_MODE`
- `WEB_APP_PORT`
- `AZURE_TENANT_ID`
- `PROD_AZURE_CLIENT_ID`
- `PROD_AZURE_CLIENT_SECRET`
- `AZURE_CLIENT_REDIRECT_URI_TEST`
- `AZURE_CLIENT_REDIRECT_URI_PRODUCTION`
- `OIDC_CALLBACK_URL_TEST`
- `OIDC_CALLBACK_URL_PROD`
- `OIDC_AUTHORITY_URL`
- `SESSION_SECRET`
- `SQL_SERVER`
- `SQL_DATABASE`
- `PURVIEW_ACCOUNT_NAME`
- `AZ_SUBSCRIPTION_ID`
- `AZ_RESOURCE_GROUP`
- `AZ_LOCATION`
- `AZ_APP_SERVICE_PLAN`
- `AZ_APP_SERVICE_SKU`
- `AZ_WEBAPP_NAME`
- `AZ_ACR_NAME`
- `AZ_DEPLOY_TENANT_ID`
- `AZ_DEPLOY_CLIENT_ID`
- `AZ_DEPLOY_CLIENT_SECRET`
- `PROD_ACR_LOGIN_SERVER`
- `PROD_CONTAINER_IMAGE_REPOSITORY`
- `PROD_CONTAINER_IMAGE_TAG`
- `PROD_APP_BASE_URL`
- `PROD_APP_ENV`
- `PROD_LOG_LEVEL`
- `PROD_MOCK_AUTH_ENABLED`
- `PROD_APP_STARTUP_COMMAND`
- `PROD_SMOKE_MAX_RETRIES`
- `PROD_SMOKE_RETRY_INTERVAL_SEC`

## 运行时原则

1. 所有运行时配置仅来自环境变量。
2. 仓库内不记录任何 secret value。
3. `MOCK_AUTH_ENABLED` 默认值必须为 `False`。
4. mock auth 只能在自动化测试上下文开启。
5. 网站运行链路只访问网站 own backend APIs，不调用 external APIs。

## 可选扩展变量

为保持最小可运行实现，以下变量为可选：

- `SQL_DRIVER`
- `SQL_CONNECTION_STRING`
- `PURVIEW_API_BASE_URL`
- `GRAPH_API_BASE_URL`
- `SESSION_COOKIE_NAME`
- `SESSION_MAX_AGE_SECONDS`
- `SESSION_COOKIE_HTTPS_ONLY`
- `WEBSITES_PORT`

## OIDC_AUTHORITY_URL 格式

- 推荐值：`https://login.microsoftonline.com/<tenant-id>`
- 兼容值：`https://login.microsoftonline.com/<tenant-id>/v2.0` 或 `https://login.microsoftonline.com/<tenant-id>/oauth2/v2.0`
- 应用会统一规范化为 Entra ID 的 `/oauth2/v2.0/authorize` 与 `/oauth2/v2.0/token` 端点，避免因旧格式缺少 `/oauth2` 导致 404。

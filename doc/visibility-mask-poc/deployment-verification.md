# 部署与启动验证

## 本地 Linux 启动

- 计划命令：`bash scripts/dev/start-local.sh`
- 当前状态：**已验证通过**
- 验证记录：
  1. `bash -n scripts/dev/start-local.sh` 语法检查通过；
  2. 在 `.venv` 中执行 `APP_ENV=test MOCK_AUTH_ENABLED=true SESSION_SECRET=test-session-secret WEB_APP_PORT=8010 bash scripts/dev/start-local.sh`；
  3. Uvicorn 成功启动并监听 `http://0.0.0.0:8010`；
  4. 对 `http://127.0.0.1:8010/` 发起探测时，`HEAD` 返回 `405 Method Not Allowed`，说明服务已正常响应且首页仅允许 `GET`；
  5. 启动脚本已修正为从仓库根目录运行 `uvicorn app.main:app`。
  6. 额外完成真实运行验证：以 `APP_ENV=test MOCK_AUTH_ENABLED=true SESSION_SECRET=test-session-secret` 启动 `uvicorn app.main:app --host 127.0.0.1 --port 8000`，并成功访问首页、登录、读取 bootstrap 数据、更新并回滚策略、调用 `POST /api/external/mask`。

## 自动化测试流程

- 计划命令：`bash scripts/dev/run-tests.sh`
- 当前状态：**已验证通过**
- 验证结果：
  - `bash -n scripts/dev/run-tests.sh` 语法检查通过；
  - 执行 `APP_ENV=test MOCK_AUTH_ENABLED=true SESSION_SECRET=test-session-secret bash scripts/dev/run-tests.sh` 后，pytest **29 项全部通过**。

## Azure CLI 环境变量脚本

- 目标脚本：`scripts/azure/set-webapp-env.sh`
- 当前状态：已完成脚本实现与语法检查。
- 验证记录：
  - `bash -n scripts/azure/set-webapp-env.sh` 语法检查通过；
  - 脚本已实现必要环境变量校验、Azure 登录检查与 `az webapp config appsettings set` 批量写入逻辑。
- 限制说明：当前 CLI 环境未提供可直接执行的 Azure 登录上下文、目标订阅/资源组/Web App 参数，因此未进行真实写入验证。

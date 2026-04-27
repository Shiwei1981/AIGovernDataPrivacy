# 实现验证与测试闸门审查报告

## 结论

- **Gate Decision**: PASS
- **是否放行**: 是
- **严重级别统计**: Critical 0 / High 0 / Medium 0 / Low 0

本次审查按第 13 步要求完成了 Linux 本地 bash 启动、自动化测试、页面主流程验证、数据库读写验证，并结合验证过程修复了真实环境下暴露的问题。

## 验证范围与结果

| 检查项 | 结果 | 证据 |
|---|---|---|
| 在 Linux 服务器上直接使用 bash 启动服务 | 通过 | `bash scripts/dev/start-local.sh` 已实际启动服务并成功响应 `http://127.0.0.1:8010/`；见 `doc/visibility-mask-poc/deployment-verification.md` |
| 运行自动化测试覆盖主要功能 | 通过 | `APP_ENV=test SESSION_SECRET='test-session-secret' MOCK_AUTH_ENABLED=true pytest tests/website tests/external_api tests/integration -q`，结果 **29 passed** |
| 主要页面与核心业务流程可执行 | 通过 | 已完成浏览器侧登录、首页加载、当前策略读取、策略更新、策略回滚；截图见 `doc/visibility-mask-poc/screenshots/` |
| 数据库连接、读取、写入可用 | 通过 | 首页 bootstrap 读取真实 Azure SQL 数据；网站策略更新成功写回并已改回原值；`POST /api/external/mask` 成功返回结果并执行写日志路径 |

## 实际执行的关键命令

```bash
cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy
APP_ENV=test MOCK_AUTH_ENABLED=true SESSION_SECRET=test-session-secret WEB_APP_PORT=8010 bash scripts/dev/start-local.sh
```

```bash
cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy
APP_ENV=test SESSION_SECRET='test-session-secret' MOCK_AUTH_ENABLED=true pytest tests/website tests/external_api tests/integration -q
```

```bash
curl -H 'Content-Type: application/json' \
  -d '{"MaskInput":"Sensitive123","QualifiedName":"manual.validation.mask"}' \
  http://127.0.0.1:8000/api/external/mask
```

## 页面验证摘要

1. 点击 `Login` 后，mock auth 成功建立网站会话，页面显示 `tester@contoso.com (mock)`。
2. 首页成功加载真实 `classification`、`entra_group_name`、`visibility_code` 与联合策略表。
3. 选择 `aigovern.customer_address` + `HRGroup` 后，页面自动读取当前 `Visibility Code = DENY`。
4. 将该记录改为 `ALLOW` 并提交后，页面提示成功且联合策略表刷新。
5. 同次验证中已将该记录改回 `DENY`，确认写入可逆且已回滚。
6. 浏览器验证期间未观察到 `/api/external/query-visibility` 或 `/api/external/mask` 页面侧误调用。

## 验证过程中发现的问题与修复

### 1. 网站 bootstrap 在真实数据库上返回 500

- **现象**: `/api/web/bootstrap` 在真实库上返回 `BOOTSTRAP_LOAD_FAILED`
- **原因分析**: 真实数据库 `ID` 列返回整数，而实现层把网站 option payload 的 `id` 强约束成字符串，导致 Pydantic 校验失败
- **修复**:
  - `app/models/common.py`
  - `app/models/web/bootstrap.py`
  - `tests/website/test_bootstrap_api.py`
- **结果**: bootstrap 恢复正常，且新增回归测试覆盖 numeric ID 场景

### 2. 规划与实现对 session 行为表述不一致

- **现象**: 规划文档中曾把网站链路表述为完全无状态，与已澄清的 server-side session cookie 决策冲突
- **原因分析**: `/plan` 产物延续了模板化“stateless web application”措辞，没有体现 POC 单实例约束
- **修复**:
  - `specs/001-visibility-mask-poc/plan.md`
  - `specs/001-visibility-mask-poc/research.md`
  - `specs/001-visibility-mask-poc/spec.md`
- **结果**: 文档已收敛为“external APIs 无状态，网站登录后链路允许服务端 session cookie”

### 3. 宪章产物仍是占位模板

- **现象**: `.specify/memory/constitution.md` 仍含模板占位符
- **原因分析**: 前序 `/constitution` 产物未真正替换模板内容
- **修复**:
  - `.specify/memory/constitution.md`
  - `.specify/templates/constitution-template.md`
- **结果**: 已形成正式项目宪章，可直接约束后续 Spec Kit 工作流

### 4. Session cookie 安全行为未环境驱动

- **现象**: `https_only` 之前为硬编码 `False`
- **原因分析**: 会话中间件缺少按环境切换或环境覆盖能力
- **修复**:
  - `app/config.py`
  - `app/auth/session.py`
  - `tests/integration/test_settings_runtime.py`
  - `doc/visibility-mask-poc/env-vars.md`
- **结果**: 生产环境默认启用 secure cookie，同时支持 `SESSION_COOKIE_HTTPS_ONLY` 显式覆盖

## 证据文件

- `doc/visibility-mask-poc/manual-test-results.md`
- `doc/visibility-mask-poc/test-evidence.md`
- `doc/visibility-mask-poc/deployment-verification.md`
- `doc/visibility-mask-poc/screenshots/01-home-after-login.png`
- `doc/visibility-mask-poc/screenshots/02-current-policy-loaded.png`
- `doc/visibility-mask-poc/screenshots/03-policy-updated.png`
- `doc/visibility-mask-poc/screenshots/04-policy-reverted.png`

## 非阻塞说明

- `scripts/azure/set-webapp-env.sh` 已实现并完成语法检查，但当前会话未对真实 Azure Web App 执行写入验证，因为缺少可直接使用的目标资源参数与登录上下文。

# Implementation Plan: AIGovernDataPrivacy POC 双界面数据可见性与掩码治理

**Branch**: `002-visibility-mask-poc` | **Date**: 2026-04-25 | **Spec**: `specs/001-visibility-mask-poc/spec.md`  
**Input**: Feature specification from `/specs/001-visibility-mask-poc/spec.md`

## Summary

本次规划聚焦单一 Azure Web App POC：同一 FastAPI 应用同时提供静态网站资源、网站 own backend APIs，以及对外 `QueryVisibility` / `Mask` 两个外部 API，但在运行时保持网站链路与外部 API 链路逻辑隔离。实现将采用 HTML5 + Bootstrap + vanilla JavaScript 构建网站前端，Python 3.12 + FastAPI 构建后端；运行时认证使用公司 Entra ID，由 FastAPI 处理 OIDC callback 并签发 HTTP-only session cookie；所有运行参数通过环境变量注入。规划中显式纳入 Linux 本地 bash 测试流、Azure Web App HTTPS 平台证书指导、Linux Azure CLI 环境变量配置脚本、真实数据库元数据复核后再接受 SQL、以及 `doc/` 下中文手工验证证据。

分阶段交付将按以下顺序推进：
1. Phase 0：技术调研与真实 schema 复核方案落定；
2. Phase 1：完成数据模型、接口契约、快速启动与测试/部署设计；
3. Phase 2：仅定义实现阶段分批交付、风险、缓解与回滚策略，不生成 `tasks.md`。

## Technical Context

**Language/Version**: Python 3.12（website backend APIs / external APIs）；HTML5 + Bootstrap 5 + vanilla JavaScript（frontend static assets）  
**Primary Dependencies**: FastAPI, Uvicorn, Authlib（OIDC login callback）, Starlette SessionMiddleware, httpx, pyodbc, Pydantic v2, pytest, pytest-asyncio, respx/HTTPX mocking  
**Storage**: Azure SQL Database；范围内仅访问并复核 `dbo.classification`、`dbo.entra_group_name`、`dbo.visibility_code`、`dbo.visibility_policy`、`dbo.visibility_query_log`、`dbo.mask_log`  
**Testing**: pytest + FastAPI TestClient/HTTPX；自动化覆盖网站 own backend APIs 与两个外部 API；mock auth 仅通过环境变量启用且默认 `False`；网站页面与关键 UI 流程使用手工验证并在 `doc/` 留存中文证据  
**Target Platform**: Linux 开发/测试；Azure Web App for Linux 生产  
**Project Type**: 单一部署单元的 FastAPI web application；external APIs 保持无状态 HTTP 调用模式，网站浏览器链路使用短生命周期的服务端 session cookie 完成登录后访问  
**Performance Goals**: POC 演示条件下，外部 API 单次请求目标响应时间 ≤ 5 秒（不含上游云服务不可控抖动）；网站页面初始化数据加载目标 ≤ 3 秒；失败响应必须立即显式返回，不做隐藏重试  
**Constraints**: 仅环境变量配置；本地/开发使用 HTTP；生产 HTTPS 依赖 Azure Web App 平台证书；无默认回退链；console 输出错误；网站 runtime flow 不调用 `QueryVisibility` / `Mask`；同一应用身份访问 Entra ID、Purview API、Azure SQL Database  
**Scale/Scope**: 严格 POC；不纳入 HA、监控、DR、备份、故障切换、性能工程、批量治理或额外后台任务

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] 所有 spec/plan/design/runbook/AI 报告内容使用中文；代码、注释、日志、workflow/customization artifacts 继续使用英文。
- [x] 范围保持在 POC，不增加 HA、性能工程、备份、监控、DR、故障切换或其他超范围平台能力。
- [x] 运行时失败行为显式：console error、API 显式失败响应、网站 UI 在可行时显示错误原因，不引入隐藏 retry/fallback。
- [x] 所有运行时配置均来自环境变量；不复制任何 secret value；`.env.local.PurviewIntegrated` 如被参考，仅用于变量命名和含义。
- [x] 交付目标是完整可运行实现；后续代码文件与脚本文件均需带简短英文头部注释。
- [x] SQL 进入代码或文档前必须先复核 live DB metadata；当前计划仅保留复核前提与查询策略，不接受未复核 SQL。
- [x] 前端固定为 HTML5 + Bootstrap + vanilla JavaScript；网站 backend APIs 与 external APIs 固定为 Python + FastAPI；external APIs 保持无状态 HTTP，网站登录后链路允许使用服务端 session cookie。
- [x] 网站前端、网站 backend APIs、external APIs 固定打包为一个 Azure Web App 部署单元。
- [x] 运行时认证固定为公司 Entra ID + `PROD_AZURE_CLIENT_ID` / `PROD_AZURE_CLIENT_SECRET`；mock auth 仅为自动化测试可开关且默认 `False`。
- [x] 开发/测试固定在 Linux 上通过 bash 从仓库/代码目录启动；自动化测试覆盖网站 own backend APIs 与两个 external APIs；本地保持 HTTP。
- [x] 生产固定为 Azure Web App，环境变量经 App Settings 注入，HTTPS 使用平台证书，并交付 Linux Azure CLI 环境变量设置脚本。
- [x] 文档、部署说明、测试证据、AI 产出统一规划在 `doc/` 下。

## Project Structure

### Documentation (this feature)

```text
specs/001-visibility-mask-poc/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
app/
├── main.py              # FastAPI application entry
├── api/
│   ├── external/        # QueryVisibility and Mask routes
│   └── web/             # Website own backend APIs
├── auth/                # OIDC callback and session handling
├── services/            # Stateless business services
├── integrations/        # Entra, Purview, Azure SQL integration adapters
├── data_access/         # SQL access validated against the real schema
├── static/              # HTML5 + Bootstrap + vanilla JavaScript assets
└── models/              # Pydantic request/response models

tests/
├── website/             # Automated website function tests
├── external_api/        # Automated tests for the two external APIs
├── integration/         # Cross-flow integration tests
└── fixtures/            # Mock auth and test data fixtures

scripts/
└── azure/               # Linux Azure CLI scripts, including env var setup

doc/                     # Chinese requirements, design, runbooks, evidence, AI reports
```

**Structure Decision**: 采用单应用目录结构：`app/` 内按 `api/external`、`api/web`、`services`、`integrations`、`data_access`、`static` 分层；`tests/` 单独覆盖 website own backend APIs、external APIs 与 integration；`scripts/azure/` 放置 Linux Azure CLI 环境变量脚本；`doc/` 作为所有中文设计/运行/验证证据根目录。该结构直接服务“一个 Azure Web App、两个逻辑面、网站链路与外部 API 链路隔离”的实现目标。

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| 无 | N/A | N/A |

## Phase 0：研究与方案收敛

### 研究主题

1. **OIDC 与网站会话策略**
   - 明确 FastAPI 中采用 Authlib + OIDC callback；
   - 采用 FastAPI/Starlette 管理的 HTTP-only session cookie；
   - cookie 中仅保留 opaque session identifier，用户信息保留在服务端；
   - 结合 POC 单实例部署假设，允许使用进程内短生命周期 session store；该取舍不扩展为 HA、多实例或跨实例共享方案。
2. **Purview / Entra / Azure SQL 集成方式**
   - 使用同一应用身份访问三类资源；
   - 确认 Purview 分类获取失败时显式记录错误；无分类使用 `no_classification` 继续，多分类按最小 `visibility-code-ID` 仲裁；
   - 确认 Entra group name 需要做去重、大小写规整、符号标准化。
3. **真实数据库元数据复核策略**
   - 在接受任何 SQL 前，先检查目标环境 `INFORMATION_SCHEMA.COLUMNS`、`sys.columns`、`sys.tables`、`sys.schemas`；
   - 重点确认带连字符列名（如 `visibility-code`、`classification-ID`）的真实命名与数据类型；
   - 确认日志表 `log-datetime` 是否需显式应用层 UTC 写入；
   - 将复核结果沉淀到 `doc/`，并据此最终确认 repository 内 SQL/查询语句。
4. **测试与证据策略**
   - 自动化聚焦 website own backend APIs、`QueryVisibility`、`Mask`；
   - 手工验证网站页面与关键交互流程，并将中文步骤、截图、结果置于 `doc/`；
   - mock auth 仅在测试时打开。

### Phase 0 输出

- `specs/001-visibility-mask-poc/research.md`
- `doc/` 下后续应补充的 live DB metadata 复核记录与手工验收证据目录规划

## Phase 1：设计与契约

### 设计重点

1. **数据模型**
   - 以六张已验证基线表为主；
   - 补充网站会话、策略更新命令、外部 API 请求/响应等逻辑实体；
   - 显式描述 QueryVisibility 决策路径与 Mask 审计路径。
2. **接口契约**
   - 外部 API：`POST /api/external/query-visibility`、`POST /api/external/mask`；
   - 网站 own backend APIs：登录回调、会话检查、首页初始化数据、当前映射查询、策略更新；
   - 统一失败结构，严格区分网站 API 与 external API 路由空间。
3. **快速启动**
   - 规划 Linux 开发机 bash 启动方式；
   - 规划自动化测试命令；
   - 规划 Azure Web App 环境变量脚本和部署验证步骤；
   - 规划 `doc/` 中手工验证证据的输出位置。
4. **Agent Context**
   - 将 `.github/copilot-instructions.md` 中计划引用更新为当前 `plan.md`。

### Phase 1 输出

- `specs/001-visibility-mask-poc/data-model.md`
- `specs/001-visibility-mask-poc/quickstart.md`
- `specs/001-visibility-mask-poc/contracts/external-apis.openapi.yaml`
- `specs/001-visibility-mask-poc/contracts/website-backend.openapi.yaml`
- `.github/copilot-instructions.md`

## Phase 2：实施分期规划（仅规划，不生成 tasks）

### Phase 2A：应用骨架与配置接入

- 建立单一 FastAPI 应用与静态资源目录；
- 建立环境变量加载、配置校验、应用启动入口；
- 建立统一错误模型与日志输出策略。

### Phase 2B：认证与网站 own backend APIs

- 接入 Entra ID 登录、OIDC callback、session cookie；
- 提供网站 own backend APIs；
- 实现首页数据加载与策略更新 API；
- 确保网站运行链路不会调用 `QueryVisibility` / `Mask`。

### Phase 2C：外部 API 与数据访问

- 实现 `QueryVisibility`；
- 实现 `Mask`；
- 实现 DB 查询与日志写入；
- 在 live metadata 复核通过后，才接受最终 SQL。

### Phase 2D：验证与证据

- 自动化测试覆盖网站 own backend APIs + 两个 external APIs；
- 手工验证网站页面与关键 UI；
- 在 `doc/` 产出中文部署记录、测试证据、AI 报告。

## 风险、缓解与回滚

| 风险 | 影响 | 缓解策略 | 回滚方式 |
|------|------|----------|----------|
| Purview 对单个 `QualifiedName` 返回 0 条或多条分类 | 可能导致策略选择不稳定 | 0 条时使用 `no_classification`；多条时在所有候选策略中选择最小 `visibility-code-ID`，并在测试中覆盖该路径 | 如结果不符合预期，回滚到上一版 QueryVisibility 分类决策逻辑 |
| Entra group name 命名存在大小写/符号差异 | 错误匹配策略 | 在服务层统一做 normalization + 去重，并记录测试样例 | 如匹配异常，回滚到上一个稳定 normalization 规则版本 |
| 数据库真实 schema 与当前基线不一致 | SQL 失效或误写 | 实施前先做 live metadata 复核；未复核前不接受最终 SQL 进入代码/文档 | 暂停 SQL 合并，仅保留设计文档，不发布对应 DB 变更 |
| OIDC 登录在 Azure Web App 回调配置错误 | 网站不可登录 | 先在 dev/test 用 mock auth 做 API 自动化，再在预发布验证真实回调 URI 与 cookie 配置 | 回滚到仅保留外部 API 演示或关闭网站入口，直到登录配置修复 |
| 单应用承载两类 API 导致逻辑耦合 | 网站错误调用 external APIs | 路由、服务层、测试三层隔离；单独测试禁止网站 runtime 触达 external API service | 回滚到上一版隔离清晰的应用结构与路由绑定 |

## Linux 开发/测试直连流程

1. 从仓库根目录创建并激活 Python 环境，安装依赖：
   - `cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy`
   - `python -m venv .venv`
   - `source .venv/bin/activate`
   - `pip install -r requirements.txt`
2. 从代码目录启动应用（实现阶段目标路径为 `app/`）：
   - `cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy/app`
   - `uvicorn main:app --host 0.0.0.0 --port 8000 --reload`
3. 从仓库根目录运行自动化测试：
   - `cd /home/shiwei/AIGovernDemoCode/AIGovernDataPrivacy`
    - `MOCK_AUTH_ENABLED=true pytest tests/website tests/external_api tests/integration -q`
4. 手工验证网站页面与关键流程，并将中文证据输出到 `doc/visibility-mask-poc/`。

## Azure Web App 生产部署指导

- 部署目标为单一 Azure Web App for Linux；
- 前端静态资源由同一 FastAPI 应用提供，不拆分 Storage Static Website 或第二服务；
- HTTPS 使用 Azure Web App 平台证书与默认 TLS 终止能力，不额外引入 Key Vault 证书集成；
- 环境变量通过 Azure Web App App Settings 注入，包含但不限于：
  - `PROD_AZURE_CLIENT_ID`
  - `PROD_AZURE_CLIENT_SECRET`
  - `SQL_SERVER`
  - `SQL_DATABASE`
  - `MOCK_AUTH_ENABLED`
  - Purview/Graph/OIDC 所需 endpoint、tenant、redirect URI 相关变量
- 必须交付 `scripts/azure/set-webapp-env.sh`（Linux Azure CLI script）用于批量配置环境变量。

## 设计后宪章复核（Post-Design）

- [x] 设计产出继续保持中文文档 / 英文代码与工作流边界。
- [x] 设计未引入第二部署单元、后台 worker、消息队列或其他超出 POC 的平台组件。
- [x] 所有失败路径均保持显式化，且未引入默认回退。
- [x] 环境变量仍为唯一运行时配置源，脚本交付路径已明确为 `scripts/azure/`。
- [x] 网站逻辑与 external APIs 的运行链路隔离已体现在 API 契约与分层设计中。
- [x] 自动化测试、手工验证证据、部署指引均已规划到 `tests/` 与 `doc/`。
- [x] live DB metadata 复核已作为接受 SQL 的前置门禁保留，未跳过。

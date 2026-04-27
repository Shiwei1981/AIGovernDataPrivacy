# 研究记录：AIGovernDataPrivacy POC 双界面数据可见性与掩码治理

## 1. Web 技术栈与部署形态

### 决策

采用 **Python 3.12 + FastAPI** 作为统一后端框架，采用 **HTML5 + Bootstrap 5 + vanilla JavaScript** 作为网站前端，所有内容打包为 **一个 Azure Web App for Linux** 部署单元。

### 理由

- 与用户固定决策和宪章完全一致；
- FastAPI 可同时承载静态资源、网站 own backend APIs、external APIs；
- 单部署单元最符合 POC 最短路径，避免额外运维复杂度；
- 静态前端资源由同一应用提供，可减少跨域与部署漂移。

### 备选方案

- **前后端分离为两个部署单元**：被拒绝，因为违反单一 Azure Web App 约束。
- **SPA 框架（React/Vue）**：被拒绝，因为超出 POC 必要复杂度，且不符合固定前端技术决策。

## 2. 网站认证与会话策略

### 决策

网站登录采用 **Entra ID OIDC Authorization Code Flow**，由 FastAPI 处理 callback；会话采用 **HTTP-only session cookie**，由服务端控制签发与校验；自动化测试中通过 `MOCK_AUTH_ENABLED=true` 打开 mock auth，默认值保持 `False`，并优先沿用现有 `AZURE_TENANT_ID`、`OIDC_AUTHORITY_URL`、`AZURE_CLIENT_REDIRECT_URI_*`、`OIDC_CALLBACK_URL_*` 等变量命名。

### 理由

- 满足“FastAPI-managed OIDC callback + session cookie”的固定要求；
- HTTP-only cookie 适合浏览器访问网站 own backend APIs；
- 将 mock auth 严格限制在自动化测试，符合宪章与 spec。

### 备选方案

- **浏览器长期保存 Bearer Token**：被拒绝，因为与已澄清的 session cookie 模式不一致。
- **服务器内存态 session store**：作为 POC 可接受的最小实现。最终取舍为“cookie 仅保存 opaque session identifier，用户信息保留在服务端短生命周期 store”，理由是它满足已澄清的 server-side session cookie 决策，且与单实例 Azure Web App POC 范围一致；不扩展为跨实例共享或 HA 会话方案。

## 3. 外部依赖访问方式

### 决策

使用 **同一应用身份** 访问 Entra ID、Purview API 与 Azure SQL Database；运行时凭据仅通过环境变量提供，核心包括 `PROD_AZURE_CLIENT_ID`、`PROD_AZURE_CLIENT_SECRET`、`SQL_SERVER`、`SQL_DATABASE`。

### 理由

- 完全符合用户固定决策；
- 减少多身份管理复杂度；
- 环境变量注入更适配 Azure Web App App Settings。

### 备选方案

- **不同资源使用不同应用身份**：被拒绝，因为会增加配置与治理复杂度，且不符合固定决策。
- **配置文件存储密钥**：被拒绝，因为违反宪章“环境变量唯一配置源”。

## 4. QueryVisibility 判定与失败策略

### 决策

`QueryVisibility` 必须将以下情况统一视为显式失败：

1. Purview 调用失败；
2. Purview 返回无分类；
3. Purview 返回多个分类且不能唯一确定单一分类；
4. 数据库中无法解析出唯一有效策略。

成功路径中，使用匹配分类 + 规整后的 Entra group name 集合查找候选策略，取最小 `visibility-code-ID`，解析 `visibility-code` 返回，并写入 `dbo.visibility_query_log`，`log-datetime` 由应用层写 UTC。

### 理由

- 完全符合 spec 与固定决策；
- 可避免隐式默认值掩盖真实治理问题；
- 应用层写 UTC 时间更利于跨环境验收。

### 备选方案

- **多分类仲裁或默认分类**：默认分类仍被拒绝；多分类时允许在所有命中策略中取最小 `visibility-code-ID` 作为结果。
- **数据库默认时间戳**：被拒绝，因为已明确要求应用层写 UTC。

## 5. Entra group name 匹配策略

### 决策

在服务层对 Entra group name 执行：

- trim；
- 去重；
- 小写规整；
- 去除常见符号差异影响的 normalization；
- 与数据库侧 `entra_group_name` 做等价匹配。

### 理由

- 直接满足 FR-008；
- 能降低命名差异造成的策略误判；
- 该逻辑应在 automated tests 中形成明确样例。

### 备选方案

- **仅做大小写忽略**：不足以覆盖符号差异。
- **不做规整，完全精确匹配**：与需求不符。

## 6. 数据访问与 SQL 接受门禁

### 决策

在最终 SQL 进入代码或文档前，必须先对 live DB metadata 做一次复核。复核范围至少包括：

- `INFORMATION_SCHEMA.COLUMNS`
- `sys.schemas`
- `sys.tables`
- `sys.columns`

重点确认六张基线表、主键列、带连字符列名、数据类型、可空性及是否需要显式 quoting。复核结果需沉淀至 `doc/`，并作为接受 SQL 的前置证据。

### 理由

- 宪章要求“真实验证”；
- 用户已明确要求“verified DB baseline must still be revalidated before final SQL is accepted”；
- 当前 planning 阶段可以接受基线定义，但不能把未复核 SQL 视为最终版。

### 备选方案

- **直接依据 spec 编写最终 SQL**：被拒绝，因为缺少 live metadata 二次确认。
- **完全依赖 ORM 自动生成 SQL**：被拒绝，因为带连字符字段需要明确验证 quoting 行为。

## 7. 测试与证据策略

### 决策

- 自动化测试仅聚焦：
  - 网站 own backend APIs
  - `QueryVisibility`
  - `Mask`
- 网站页面与关键 UI 流程通过手工验证补足；
- 所有手工验证必须形成 **中文、可复现** 的证据并存放在 `doc/`；
- 本地 Linux 测试使用 bash 直接从仓库/代码目录执行。

### 理由

- 完全符合 spec 与用户要求；
- 在 POC 范围内兼顾真实演示价值与实现成本。

### 备选方案

- **全量 UI 自动化**：被拒绝，因为超出当前 POC 必要范围。
- **仅手工测试 API**：被拒绝，因为用户要求自动化覆盖网站 own backend APIs 与两个 external APIs。

## 8. 生产部署与 HTTPS 策略

### 决策

生产环境部署到 **Azure Web App for Linux**，HTTPS 使用 **Azure Web App 平台证书 / 平台 TLS 终止能力**；交付一个 **Linux Azure CLI** 脚本用于设置环境变量。

### 理由

- 符合宪章与用户固定要求；
- 避免在 POC 中引入 Key Vault 证书管理等额外复杂度。

### 备选方案

- **自建证书管理或 Key Vault 集成**：被拒绝，因为超出 POC 范围。

## 研究结论

当前规划阶段不存在未决技术澄清项；唯一保留的实施前门禁是：**在最终 SQL 被接受前，必须完成 live DB metadata 复核并产出 `doc/` 证据。**

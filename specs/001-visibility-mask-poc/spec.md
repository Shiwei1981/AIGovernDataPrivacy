# Feature Specification: AIGovernDataPrivacy POC 双界面数据可见性与掩码治理

**Feature Branch**: `002-visibility-mask-poc`  
**Created**: 2026-04-25  
**Status**: Draft  
**Input**: User description: "Build one POC application package with two logically separate surfaces: external APIs `QueryVisibility` and `Mask`, plus an internal website with its own backend APIs, and the website runtime MUST NOT call `QueryVisibility` or `Mask`."

## Clarifications

### Session 2026-04-25

- Q: 网站在完成公司 Entra ID 登录后，后续访问网站 own backend APIs 应采用哪种会话方式？ → A: FastAPI server-side session cookie
- Q: 如果 Purview 针对一个 `QualifiedName` 返回“无分类”或“多个分类，无法唯一确定单一分类”，`QueryVisibility` 应如何处理？ → A: 无分类时使用 `no_classification` 继续；多分类时汇总所有命中策略并取最小 `visibility-code-ID`
- Q: `dbo.visibility_query_log`.`log-datetime` 与 `dbo.mask_log`.`log-datetime` 由哪一侧写入？ → A: 应用层写入 UTC 时间戳
- Q: 网站功能验证最低达标方式是什么？ → A: 页面可手工验证，自动化只覆盖 API
- Q: 网站前端在同一个 Azure Web App 中应采用哪种交付形态？ → A: 静态 HTML/Bootstrap/原生 JS，由 FastAPI 提供静态资源与 API

## User Scenarios & Testing *(mandatory)*

### User Story 1 - 外部调用方查询数据可见性 (Priority: P1)

作为外部系统调用方，我希望提交 `QualifiedName` 和 `UserPrincipalName` 后，获得该用户针对目标数据资产的可见性结果，以便在后续业务流程中按照授权级别处理数据访问。

**Why this priority**: `QueryVisibility` 是本 POC 的核心治理判定能力，直接体现 Purview、Entra ID 与策略表联动后的治理结果。

**Independent Test**: 仅实现本故事即可通过一次独立 API 调用验证分类解析、组匹配、策略解析、日志写入与成功/失败返回，形成可演示的最小治理闭环。

**Acceptance Scenarios**:

1. **Given** `QualifiedName` 能在 Purview 中解析出一个可匹配的分类，且 `UserPrincipalName` 能解析出多个 Entra group name，**When** 调用 `QueryVisibility`，**Then** 系统必须依据 `dbo.visibility_policy` 的关联关系找到所有匹配策略，取最小的 `dbo.visibility_policy`.`visibility-code-ID`，解析出最终 `visibility`，写入一条 `dbo.visibility_query_log`，并返回成功 JSON。
2. **Given** Entra ID 返回的 group name 列表包含重复项、大小写差异或符号差异，**When** 调用 `QueryVisibility`，**Then** 系统必须仍能完成容错匹配，不因重复或命名差异导致错误策略结果。
3. **Given** Purview 调用失败，**When** 调用 `QueryVisibility`，**Then** 系统必须将错误打印到 console，并返回包含失败码与失败消息的失败响应。
4. **Given** Purview 返回的分类集合与数据库策略表无法解析出任何有效候选策略，**When** 调用 `QueryVisibility`，**Then** 系统必须返回显式失败信息，不得使用默认可见性或隐式回退。

---

### User Story 2 - 外部调用方执行掩码 (Priority: P1)

作为外部系统调用方，我希望提交原始字符串和目标数据资产标识后，获得等长的 `*` 掩码结果，并保留审计记录，以便在展示或传递数据时避免暴露原文。

**Why this priority**: `Mask` 是第二个外部治理能力，和可见性查询共同构成 POC 对外能力边界。

**Independent Test**: 仅实现本故事即可通过一次独立 API 调用验证请求契约、掩码规则、日志写入与成功/失败返回。

**Acceptance Scenarios**:

1. **Given** `MaskInput` 为任意字符串且 `QualifiedName` 有值，**When** 调用 `Mask`，**Then** 系统必须返回与 `MaskInput` 长度一致、全部由 `*` 组成的 `MaskOutput`。
2. **Given** `Mask` 成功执行，**When** 返回 `MaskOutput`，**Then** 系统必须同步写入一条 `dbo.mask_log`，其中 `mask-method` 为 `*`，`mask-output` 为实际返回值。
3. **Given** `Mask` 处理过程中发生失败，**When** API 返回结果，**Then** 响应必须包含失败码与失败消息，不得返回伪造成功结果。

---

### User Story 3 - 内部用户查看当前可见性策略 (Priority: P2)

作为内部治理用户，我希望使用公司 Entra ID 登录网站后，直接查看分类、Entra 组和当前策略映射表，以便理解当前治理配置并准备维护。

**Why this priority**: 网站是内部治理面的主要交互入口，先可读再可改，便于确认基础数据和策略现状。

**Independent Test**: 仅实现本故事即可独立验证公司 Entra ID 登录、网站自有 backend APIs、页面加载数据，以及网站运行链路与外部 API 隔离。

**Acceptance Scenarios**:

1. **Given** 内部用户已完成公司 Entra ID 登录，**When** 网站首页加载，**Then** UI 必须展示 `dbo.classification`.`classification` 全量记录、`dbo.entra_group_name`.`entra_group_name` 全量记录，以及由 `dbo.visibility_policy`、`dbo.classification`、`dbo.entra_group_name`、`dbo.visibility_code` 联合形成的策略表。
2. **Given** 正常运行中的网站页面需要加载或刷新数据，**When** 用户进行查看操作，**Then** 网站只能调用其 own backend APIs，且不得在运行链路中调用 `QueryVisibility` 或 `Mask`。
3. **Given** 用户未完成公司 Entra ID 登录，**When** 访问网站正常运行页面，**Then** 系统必须阻止进入主界面并返回显式认证失败结果。

---

### User Story 4 - 内部用户维护可见性策略 (Priority: P2)

作为内部治理用户，我希望在网站中修改现有分类与 Entra 组组合对应的可见性值，以便快速验证策略维护闭环。

**Why this priority**: 该故事完成后，POC 同时具备“查询策略结果”和“维护策略来源”两类核心治理能力。

**Independent Test**: 仅实现本故事即可验证网站编辑流、ID 解析、唯一行校验、更新生效与列表刷新。

**Acceptance Scenarios**:

1. **Given** 用户已登录并打开策略维护界面，**When** 选择 dropdown 1 的 `classification` 与 dropdown 2 的 `entra_group_name`，**Then** dropdown 3 必须自动载入当前映射的 `visibility-code`。
2. **Given** 当前映射值不在 dropdown 3 可选项中，**When** 系统尝试显示当前值，**Then** 页面必须显式报错并阻止提交。
3. **Given** 当前映射值已显示，**When** 用户尚未改变 dropdown 3，**Then** submit 按钮必须保持禁用；**When** 用户改为新的 `visibility-code`，**Then** submit 按钮才可启用。
4. **Given** 用户提交更新，**When** 系统根据所选文本解析出 `classification-ID`、`entra-group-ID` 与 `visibility-code-ID`，并找到且仅找到一条匹配的 `dbo.visibility_policy` 记录，**Then** 系统必须更新该记录的 `visibility-code-ID`，并在成功后刷新联合策略表。
5. **Given** 提交时 `classification-ID` + `entra-group-ID` 对应零条或多条 `dbo.visibility_policy` 记录，**When** 执行更新，**Then** 系统必须返回显式错误，不得更新任何记录。

---

### User Operation Flow Examples

#### 1. `QueryVisibility` 操作流示例

**示例请求 JSON**

```json
{
  "QualifiedName": "sqlserver://demo/database/customer/table/Orders/column/Email",
  "UserPrincipalName": "alice@contoso.com"
}
```

**示例操作流**

1. 外部调用方提交包含 `QualifiedName` 与 `UserPrincipalName` 的请求。
2. 系统使用 `QualifiedName` 调用 Purview，获取该数据资产相关分类。
3. 系统使用 `UserPrincipalName` 调用 Entra ID，获取用户的 Entra group name 数组。
4. 系统对 group name 执行重复项去重与容错匹配准备，确保大小写差异和符号差异不会改变匹配结果。
5. 系统将 Purview 分类与 `dbo.classification`.`classification` 匹配，再通过以下关系解析候选策略：
   - `dbo.visibility_policy`.`classification-ID` -> `dbo.classification`.`ID`
   - `dbo.visibility_policy`.`entra-group-ID` -> `dbo.entra_group_name`.`ID`
   - `dbo.visibility_policy`.`visibility-code-ID` -> `dbo.visibility_code`.`ID`
6. 系统基于匹配到的分类和 Entra group name 数组，找到所有候选策略中最小的 `dbo.visibility_policy`.`visibility-code-ID`，再解析出 `dbo.visibility_code`.`visibility-code`。
7. 系统向 `dbo.visibility_query_log` 插入一条记录，并返回结果。

**示例成功响应 JSON**

```json
{
  "visibility": "Internal"
}
```

**示例失败响应 JSON**

```json
{
  "failureCode": "PURVIEW_LOOKUP_FAILED",
  "failureMessage": "Unable to resolve classification for the provided QualifiedName."
}
```

#### 2. `Mask` 操作流示例

**示例请求 JSON**

```json
{
  "MaskInput": "Alice@example.com",
  "QualifiedName": "sqlserver://demo/database/customer/table/Orders/column/Email"
}
```

**示例操作流**

1. 外部调用方提交 `MaskInput` 与 `QualifiedName`。
2. 系统逐字符处理 `MaskInput`，将每个字符替换为 `*`，并保持原始长度不变。
3. 系统向 `dbo.mask_log` 写入一条记录，其中 `mask-method` 固定为 `*`，`mask-output` 为实际返回值。
4. 系统返回 `MaskOutput`。

**示例成功响应 JSON**

```json
{
  "MaskOutput": "*****************"
}
```

**示例失败响应 JSON**

```json
{
  "failureCode": "MASK_FAILED",
  "failureMessage": "Unable to generate masked output."
}
```

#### 3. 网站可见性策略维护操作流示例

1. 内部用户通过公司 Entra ID 完成登录。
2. 网站调用其 own backend APIs，加载 `dbo.classification`、`dbo.entra_group_name` 与联合策略表数据。
3. 用户在 dropdown 1 选择某个 `classification`，在 dropdown 2 选择某个 `entra_group_name`。
4. 网站根据当前联合策略数据自动显示对应的 dropdown 3 当前 `visibility-code`。
5. 若当前值不存在于 dropdown 3 可选项中，页面立即显示错误并阻止更新。
6. 用户将 dropdown 3 改为新的 `visibility-code` 后，submit 按钮由禁用变为可用。
7. 网站 backend API 依据所选文本分别解析到 `dbo.classification`.`ID`、`dbo.entra_group_name`.`ID`、`dbo.visibility_code`.`ID`。
8. 网站 backend API 使用 `classification-ID` 与 `entra-group-ID` 查找且仅允许一条 `dbo.visibility_policy` 目标记录。
9. 更新成功后，页面刷新联合策略表，向用户显示最新映射结果。

### Edge Cases

- Purview 返回失败、超时或无有效分类时，`QueryVisibility` 如何返回显式失败并避免默认值回退？
- Entra ID 返回的 group name 列表包含重复、大小写差异或符号差异时，如何保证匹配结果一致？
- `QueryVisibility` 找到分类但找不到任何匹配策略时，如何明确提示“无匹配策略”而不是返回空白成功？
- 网站加载时若联合策略数据中的当前 `visibility-code` 已不在 `dbo.visibility_code` 可选集合中，页面如何阻止用户在错误前提下继续提交？
- 网站提交更新时若 `classification-ID` + `entra-group-ID` 命中零条或多条 `dbo.visibility_policy`，如何确保不发生错误更新？
- `MaskInput` 为空字符串时，系统如何保持“等长返回”和日志写入规则一致？

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: 系统 MUST 打包为一个 POC application package，并在其中提供两个逻辑隔离的 surface：外部 API surface 与内部网站 surface。
- **FR-002**: 外部 API surface MUST 提供 `QueryVisibility` 与 `Mask` 两个能力。
- **FR-003**: 内部网站 surface MUST 通过其 own backend APIs 提供页面所需数据与更新能力，网站运行链路 MUST NOT 调用 `QueryVisibility` 或 `Mask`。
- **FR-004**: `QueryVisibility` 请求 JSON MUST 包含字符串字段 `QualifiedName` 与 `UserPrincipalName`。
- **FR-005**: `QueryVisibility` MUST 使用 `QualifiedName` 调用 Purview，以获取目标数据资产相关分类。
- **FR-006**: 当 Purview 调用失败时，系统 MUST 将错误打印到 console，并返回包含失败码与失败消息的失败响应。
- **FR-006a**: 当 Purview 对单个 `QualifiedName` 返回无分类结果时，`QueryVisibility` MUST 使用 `no_classification` 继续后续策略解析；当 Purview 返回多个分类时，系统 MUST 汇总所有命中候选策略并取最小的 `dbo.visibility_policy`.`visibility-code-ID`。
- **FR-007**: `QueryVisibility` MUST 使用 `UserPrincipalName` 调用 Entra ID，以获取用户的 Entra group name 数组。
- **FR-008**: `QueryVisibility` 的 group name 匹配 MUST 容忍潜在重复、大小写差异与符号差异。
- **FR-009**: `QueryVisibility` MUST 将 Purview 返回的一个或多个分类与 `dbo.classification`.`classification` 做匹配。
- **FR-010**: `QueryVisibility` MUST 基于以下已验证关系完成策略关联解析：
  - `dbo.visibility_policy`.`classification-ID` -> `dbo.classification`.`ID`
  - `dbo.visibility_policy`.`entra-group-ID` -> `dbo.entra_group_name`.`ID`
  - `dbo.visibility_policy`.`visibility-code-ID` -> `dbo.visibility_code`.`ID`
- **FR-011**: `QueryVisibility` MUST 根据匹配到的全部分类和 Entra group name 数组，找到所有候选策略中最小的 `dbo.visibility_policy`.`visibility-code-ID`。
- **FR-012**: `QueryVisibility` MUST 从 `dbo.visibility_code`.`visibility-code` 解析最终返回值。
- **FR-013**: `QueryVisibility` 成功时 MUST 向 `dbo.visibility_query_log` 插入且仅插入一条记录，其中 `qualifiedname` 等于输入 `QualifiedName`，`entra-group-name` 等于本次用于匹配的 Entra group name 数组逗号拼接结果，`visibility-code` 等于解析出的最终可见性值。
- **FR-013a**: `QueryVisibility` 向 `dbo.visibility_query_log` 写入记录时，应用层 MUST 显式写入 UTC `log-datetime`，而不是依赖隐式数据库默认值。
- **FR-014**: `QueryVisibility` 响应 JSON MUST 在成功时返回 `visibility`，失败时返回 `failureCode` 与 `failureMessage`。
- **FR-015**: `Mask` 请求 JSON MUST 包含字符串字段 `MaskInput` 与 `QualifiedName`。
- **FR-016**: `Mask` MUST 将 `MaskInput` 的每一个字符替换为 `*`，并保持输出长度与输入长度一致。
- **FR-017**: `Mask` 成功时 MUST 向 `dbo.mask_log` 插入且仅插入一条记录，其中 `qualifiedname` 等于输入 `QualifiedName`，`mask-method` 固定为 `*`，`mask-output` 等于返回的掩码结果。
- **FR-017a**: `Mask` 向 `dbo.mask_log` 写入记录时，应用层 MUST 显式写入 UTC `log-datetime`，而不是依赖隐式数据库默认值。
- **FR-018**: `Mask` 响应 JSON MUST 在成功时返回 `MaskOutput`，失败时返回 `failureCode` 与 `failureMessage`。
- **FR-019**: 网站正常运行时 MUST 要求公司 Entra ID 登录；mock auth MUST 仅允许通过环境变量开关在自动化测试中启用，且默认值 MUST 为 `False`。
- **FR-019a**: 网站完成 Entra ID 登录后，后续访问网站 own backend APIs MUST 基于 FastAPI 服务端建立并管理的 session cookie 完成，而不是要求浏览器端持有长期 bearer token。
- **FR-020**: 用户登录成功后，网站 UI MUST 展示 `dbo.classification` 全量记录，并使用 `classification` 列作为展示值。
- **FR-021**: 用户登录成功后，网站 UI MUST 展示 `dbo.entra_group_name` 全量记录，并使用 `entra_group_name` 列作为展示值。
- **FR-022**: 用户登录成功后，网站 UI MUST 展示一个由 `dbo.visibility_policy`、`dbo.classification`、`dbo.entra_group_name`、`dbo.visibility_code` 联合而成的策略表。
- **FR-023**: 网站策略编辑流 MUST 提供三个 dropdown，其中 dropdown 1 使用现有 `dbo.classification`.`classification` 值，dropdown 2 使用现有 `dbo.entra_group_name`.`entra_group_name` 值，dropdown 3 使用现有 `dbo.visibility_code`.`visibility-code` 值。
- **FR-024**: 当 dropdown 1 与 dropdown 2 已选定时，网站 MUST 自动加载并显示当前映射的 `visibility-code` 作为 dropdown 3 当前值。
- **FR-025**: 若当前映射值不在 dropdown 3 的可选值集合中，网站 MUST 抛出显式错误并阻止提交。
- **FR-026**: 用户在看到当前映射值后 MAY 手动修改 dropdown 3；在 dropdown 3 未发生变化前，submit 按钮 MUST 保持禁用。
- **FR-027**: 用户提交更新时，网站 backend API MUST 通过 `dbo.classification`.`classification` 将所选分类文本解析为 `dbo.classification`.`ID`。
- **FR-028**: 用户提交更新时，网站 backend API MUST 通过 `dbo.entra_group_name`.`entra_group_name` 将所选 Entra 组文本解析为 `dbo.entra_group_name`.`ID`。
- **FR-029**: 用户提交更新时，网站 backend API MUST 使用解析得到的 `classification-ID` 与 `entra-group-ID` 查找 `dbo.visibility_policy`，且命中结果 MUST 恰好为一条；零条或多条都 MUST 作为错误处理。
- **FR-030**: 用户提交更新时，网站 backend API MUST 通过 `dbo.visibility_code`.`visibility-code` 将所选可见性文本解析为 `dbo.visibility_code`.`ID`，并更新目标 `dbo.visibility_policy`.`visibility-code-ID`。
- **FR-031**: 网站策略更新成功后 MUST 刷新联合策略表，并向用户显示最新结果。
- **FR-032**: 外部 API 与网站 backend API 的失败结果 MUST 返回显式错误信息；网站 UI 在可行时 MUST 显示错误原因。
- **FR-033**: 系统 MUST 明确使用并仅使用以下数据表作为本功能范围内的数据结构：`dbo.visibility_query_log`、`dbo.mask_log`、`dbo.visibility_code`、`dbo.entra_group_name`、`dbo.visibility_policy`、`dbo.classification`。
- **FR-034**: 本功能 MUST 保持在宪章限定的 POC 范围内，不得扩展 HA、监控、备份、灾备、故障切换或其他推测性平台能力。
- **FR-035**: 自动化测试 MUST 覆盖网站 own backend APIs 与两个外部 API；网站页面与核心界面流程 MAY 通过手工验证完成，但手工验证步骤与结果 MUST 形成可复现的测试证据。
- **FR-036**: 网站前端 MUST 以静态 HTML5 + Bootstrap + vanilla JavaScript 资源形式交付，并由同一个 FastAPI 应用同时提供静态资源与网站 own backend APIs。

### Data Structures & Contracts

#### Verified Tables

| Table | Verified Columns | 业务用途 |
|-------|------------------|----------|
| `dbo.classification` | `ID`, `classification` | 保存可匹配的数据分类主数据 |
| `dbo.entra_group_name` | `ID`, `entra_group_name` | 保存可匹配的 Entra 组名称主数据 |
| `dbo.visibility_code` | `ID`, `visibility-code` | 保存可见性值及其排序依据 |
| `dbo.visibility_policy` | `ID`, `classification-ID`, `entra-group-ID`, `visibility-code-ID` | 保存分类与 Entra 组到可见性的映射关系 |
| `dbo.visibility_query_log` | `ID`, `qualifiedname`, `entra-group-name`, `visibility-code`, `log-datetime` | 记录每次 `QueryVisibility` 调用结果 |
| `dbo.mask_log` | `ID`, `qualifiedname`, `mask-method`, `mask-output`, `log-datetime` | 记录每次 `Mask` 调用结果 |

#### External API Contracts

**`QueryVisibility` request JSON**

```json
{
  "QualifiedName": "string",
  "UserPrincipalName": "string"
}
```

**`QueryVisibility` response JSON (success)**

```json
{
  "visibility": "string"
}
```

**`QueryVisibility` response JSON (failure)**

```json
{
  "failureCode": "string",
  "failureMessage": "string"
}
```

**`Mask` request JSON**

```json
{
  "MaskInput": "string",
  "QualifiedName": "string"
}
```

**`Mask` response JSON (success)**

```json
{
  "MaskOutput": "string"
}
```

**`Mask` response JSON (failure)**

```json
{
  "failureCode": "string",
  "failureMessage": "string"
}
```

## Constitution Alignment *(mandatory)*

- **CA-001**: 本功能限定在 POC 边界内，仅交付完成业务闭环所需能力，不引入 HA、性能工程、备份、监控、DR、故障切换或其他运营级扩展。
- **CA-002**: 所有运行时失败 MUST 打印到 console；对外 API 与网站 backend API MUST 返回显式失败结果；网站 UI 在可行时 MUST 同步呈现错误信息。
- **CA-003**: 运行时配置 MUST 全部来自环境变量；secret value MUST NOT 被复制到代码、文档、测试、AI 报告或其他提交制品。
- **CA-004**: 按宪章要求，网站前端 MUST 使用 HTML5 + Bootstrap + vanilla JavaScript，网站 backend APIs 与外部 APIs MUST 使用 Python + FastAPI；其中 external APIs MUST 保持无状态 HTTP，网站登录后链路 MAY 使用已澄清的服务端 session cookie。
- **CA-005**: 网站前端、网站 backend APIs 与外部 APIs MUST 打包为一个 Azure Web App 部署单元。
- **CA-006**: 网站正常运行时 MUST 使用公司 Entra ID 登录；mock auth MUST 保留但仅允许自动化测试通过环境变量开关启用，默认值 MUST 为 `False`。
- **CA-007**: 自动化测试范围 MUST 覆盖网站功能与两个外部 API；开发/本地测试 MUST 使用 HTTP，不为当前范围额外引入 HTTPS 证书管理。
- **CA-007a**: 基于当前澄清，自动化测试以网站 own backend APIs 与两个外部 API 为主，网站页面与核心界面流程允许通过手工验证补足，但必须保留中文测试证据。
- **CA-008**: 本功能涉及的 SQL 与数据映射 MUST 基于真实数据库元数据验证；本 spec 已使用用户提供并确认的 live metadata 作为唯一数据结构依据。
- **CA-009**: 本功能后续实现 MUST 为完整、可运行、可验证交付，不接受 placeholder、stub-only 或“后续补全”式输出。
- **CA-010**: 与本功能相关的中文需求、设计、运行、测试与 AI 证据材料如被创建，MUST 放入 `doc/` 或其受控子目录。
- **CA-011**: 虽然外部 API 与网站属于同一部署单元，但网站 runtime flow MUST 与 `QueryVisibility`、`Mask` 保持逻辑隔离，网站页面行为只能依赖其 own backend APIs。

### Key Entities *(include if feature involves data)*

- **`Classification`**: 对应 `dbo.classification`，表示可被 Purview 分类结果匹配的业务分类项，关键属性为 `ID` 与 `classification`。
- **`EntraGroupName`**: 对应 `dbo.entra_group_name`，表示可参与权限比对的 Entra 组名称，关键属性为 `ID` 与 `entra_group_name`。
- **`VisibilityCode`**: 对应 `dbo.visibility_code`，表示最终可返回或显示的可见性值，关键属性为 `ID` 与 `visibility-code`。
- **`VisibilityPolicy`**: 对应 `dbo.visibility_policy`，表示分类与 Entra 组到可见性值的映射，关键属性为 `classification-ID`、`entra-group-ID`、`visibility-code-ID`。
- **`VisibilityQueryLog`**: 对应 `dbo.visibility_query_log`，表示每次 `QueryVisibility` 的审计记录，关键属性为 `qualifiedname`、`entra-group-name`、`visibility-code`、`log-datetime`。
- **`MaskLog`**: 对应 `dbo.mask_log`，表示每次 `Mask` 的审计记录，关键属性为 `qualifiedname`、`mask-method`、`mask-output`、`log-datetime`。
- **`QueryVisibilityRequest`**: 外部查询契约，包含 `QualifiedName` 与 `UserPrincipalName` 两个字符串字段。
- **`QueryVisibilityResponse`**: 外部查询结果契约，成功时包含 `visibility`，失败时包含 `failureCode` 与 `failureMessage`。
- **`MaskRequest`**: 外部掩码契约，包含 `MaskInput` 与 `QualifiedName` 两个字符串字段。
- **`MaskResponse`**: 外部掩码结果契约，成功时包含 `MaskOutput`，失败时包含 `failureCode` 与 `failureMessage`。

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 在验收演示中，100% 的成功 `QueryVisibility` 调用都能基于已验证策略数据返回一个明确 `visibility` 值，并为每次成功调用生成且仅生成一条 `dbo.visibility_query_log` 记录。
- **SC-002**: 在验收演示中，100% 的成功 `Mask` 调用都返回与输入长度完全一致的 `MaskOutput`，并为每次成功调用生成且仅生成一条 `dbo.mask_log` 记录。
- **SC-003**: 至少 95% 的指定内部验收用户能够在 3 分钟内完成公司 Entra ID 登录并看到分类列表、Entra 组列表及联合策略表，无需人工协助。
- **SC-004**: 指定内部验收用户能够在 2 分钟内完成一次可见性策略修改，并且 100% 的成功修改都只影响一条目标 `dbo.visibility_policy` 记录且刷新后可见。
- **SC-005**: 在网站运行流验收中，100% 的页面加载、查看与策略维护操作都仅通过网站 own backend APIs 完成，对 `QueryVisibility` 与 `Mask` 的运行时调用次数为 0。

## Assumptions

- Purview 对单个 `QualifiedName` 返回无分类时，系统可使用 `no_classification` 继续策略匹配；若返回多分类，则系统在所有候选策略中选择最小的 `visibility-code-ID`。
- `QueryVisibility` 与 `Mask` 的失败响应统一采用 `failureCode` 与 `failureMessage` 字段名，以保持两个外部 API 的错误表达一致。
- `dbo.classification`、`dbo.entra_group_name`、`dbo.visibility_code` 与 `dbo.visibility_policy` 的主数据在本功能范围开始前已存在；本 POC 只覆盖查询、展示与策略更新，不新增主数据维护能力。
- 网站显示与更新所需的数据均由网站 own backend APIs 直接访问相同数据库完成，而不是通过调用 `QueryVisibility` 或 `Mask` 间接获取。
- 网站在正常运行时由 FastAPI 处理 Entra ID OIDC 回调并建立服务端 session cookie，后续页面请求与网站 own backend API 调用复用该会话。
- 两个日志表的 `log-datetime` 在成功写入时由应用层显式生成 UTC 时间戳，以便跨环境测试和验证保持一致。
- 网站页面与核心界面流程允许通过手工验证完成；自动化测试聚焦网站 own backend APIs 与两个外部 API，登录自动化仍使用 mock auth。
- 网站前端以静态 HTML5 + Bootstrap + vanilla JavaScript 形式交付，并由同一个 FastAPI 应用提供静态资源与网站 own backend APIs。
- 运行时使用同一应用身份访问 Purview、Entra ID 与 Azure SQL Database，所需配置通过环境变量注入，且不在本 spec 中展开机密值。

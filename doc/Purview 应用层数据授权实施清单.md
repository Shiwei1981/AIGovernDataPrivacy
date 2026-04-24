# Purview 应用层数据授权实施清单

## 文档目的

本文档把 [Purview 标签驱动的应用层数据授权设计](./Purview%20标签驱动的应用层数据授权设计.md) 进一步细化成一份可执行的实施清单。

这份清单面向当前仓库的真实状态：

1. 当前仓库还没有正式的业务应用代码。
2. 当前已经有 Purview 初始化文档和授权设计文档。
3. 后续需要围绕一个使用 Entra 登录、使用应用身份访问 Azure SQL 的 Web App 来实施。

因此，本文档的目标不是描述已经存在的代码，而是给出：

1. 后续代码应该长成什么样。
2. 应该优先补哪些模块。
3. 每个模块需要承担什么职责。
4. 按什么顺序实施，风险最低。

## 当前项目现状

结合当前仓库，现状可以总结为：

1. 已有项目级说明：[README.md](../README.md)
2. 已有 Purview 初始化文档：[初始化purview 环境.md](./初始化purview%20环境.md)
3. 已有高层设计文档：[Purview 标签驱动的应用层数据授权设计.md](./Purview%20标签驱动的应用层数据授权设计.md)
4. 尚无可直接挂接的后端服务代码、前端代码、数据库迁移脚本或 API 中间件

这意味着下一步最合理的动作不是直接讨论代码细枝末节，而是先明确未来代码落点和最小实施路径。

## 目标实施范围

本次实施建议聚焦在以下最小闭环：

1. 用户使用 Entra ID 登录应用。
2. 应用能识别当前用户所属 Entra 组。
3. 应用能同步 Purview 中的字段标签。
4. 应用能维护"标签 -> 允许访问组"规则。
5. 应用在查询 Azure SQL 后，能对返回字段执行过滤、掩码或拒绝。
6. 应用能记录审计日志。

本阶段不要求实现：

1. Purview 全量自动扫描编排。
2. Azure SQL 直接按最终用户做数据面授权。
3. Endpoint DLP 联动。
4. 多应用统一授权平台。

## 推荐的代码落地结构

由于当前仓库没有正式应用代码，建议后续在仓库中补出至少以下结构：

```text
src/
  auth/
    entra-auth.ts
    group-resolver.ts
  purview/
    purview-client.ts
    label-sync-job.ts
    label-mapper.ts
  authorization/
    access-decision-service.ts
    field-policy-engine.ts
    masking-strategies.ts
  data/
    sql-client.ts
    repositories/
  audit/
    audit-log-service.ts
  api/
    middleware/
      auth-middleware.ts
      authorization-middleware.ts
    routes/
  config/
    env.ts
db/
  migrations/
doc/
```

如果后续选型不是 TypeScript，这个结构也可以一一映射到 Python、C# 或 Java 包结构中。核心不是语言，而是职责边界。

## 必须新增的核心模块

### 1. 认证模块

职责：

1. 接入 Microsoft Entra ID 登录。
2. 验证用户 Token。
3. 提取用户唯一标识。
4. 提取或补查用户组信息。

最少需要提供的能力：

1. 获取 `user_object_id`
2. 获取 `user_upn` 或邮箱
3. 获取 `group_ids`
4. 在组 claim 超限时，支持通过 Microsoft Graph 补查

建议输出的标准对象：

```json
{
  "userObjectId": "...",
  "userPrincipalName": "...",
  "groupIds": ["group-object-id-1", "group-object-id-2"]
}
```

### 2. Purview 标签同步模块

职责：

1. 连接 Purview API。
2. 拉取 Azure SQL 资产、表、列标签。
3. 把 Purview 元数据落地到应用自己的缓存表。
4. 支持全量同步和增量同步。

最少需要支持：

1. 按数据源同步
2. 按表同步
3. 同步字段级标签
4. 记录同步时间与版本

不建议在线请求实时调用 Purview API 判权，标签同步应是后台任务。

### 3. 授权规则模块

职责：

1. 维护标签与 Entra 组之间的映射。
2. 维护标签对应的动作类型。
3. 给授权引擎提供统一查询接口。

最少支持的动作类型：

1. `allow`
2. `mask`
3. `deny`

建议支持的掩码方式：

1. 返回 `null`
2. 返回固定文案，例如 `***masked***`
3. 返回部分掩码值

### 4. 字段级授权引擎

职责：

1. 拿到用户组。
2. 拿到结果集字段标签。
3. 读取授权规则。
4. 对结果集逐字段裁决。

这个模块是整个方案的核心，因为真正的 A/B 差异化可见性就在这里实现。

### 5. 审计日志模块

职责：

1. 记录谁访问了什么数据。
2. 记录依据了什么标签。
3. 记录为什么被允许、掩码或拒绝。
4. 记录本次请求 ID，便于追踪。

审计日志不要只记录失败，也要记录成功。

## 建议新增的数据表

### 表 1：Purview 标签缓存表

建议表名：`purview_asset_labels`

最少字段：

| 字段 | 说明 |
| --- | --- |
| `id` | 主键 |
| `data_source_name` | 数据源名 |
| `asset_qualified_name` | Purview 资产唯一名 |
| `schema_name` | Schema 名 |
| `table_name` | 表名 |
| `column_name` | 列名 |
| `label_name` | Purview 标签 |
| `classification_names` | 分类列表 |
| `source_updated_at` | Purview 更新时间 |
| `synced_at` | 本地同步时间 |

### 表 2：标签授权规则表

建议表名：`purview_label_access_rules`

最少字段：

| 字段 | 说明 |
| --- | --- |
| `id` | 主键 |
| `label_name` | Purview 标签 |
| `allowed_group_object_id` | Entra 组 Object ID |
| `allowed_group_name` | 组名 |
| `decision_mode` | `allow` / `mask` / `deny` |
| `mask_strategy` | 掩码策略 |
| `enabled` | 是否启用 |
| `priority` | 优先级 |
| `updated_at` | 更新时间 |

### 表 3：授权审计日志表

建议表名：`data_access_audit_logs`

最少字段：

| 字段 | 说明 |
| --- | --- |
| `id` | 主键 |
| `request_id` | 请求追踪 ID |
| `user_object_id` | 用户 Object ID |
| `user_upn` | 用户登录名 |
| `group_ids_json` | 用户组列表 |
| `endpoint_name` | API 名称 |
| `table_name` | 表名 |
| `column_name` | 字段名 |
| `label_name` | 标签名 |
| `decision` | `allow` / `mask` / `deny` |
| `reason` | 判定原因 |
| `created_at` | 创建时间 |

## 面向代码的调用链

后续代码里，一次请求应当按下面的链路执行：

```text
Entra 登录
-> Auth Middleware 验证 Token
-> Group Resolver 获取用户组
-> API Handler 识别本次返回涉及的字段
-> Authorization Service 读取字段标签与规则
-> Repository 使用应用身份查询 Azure SQL
-> Field Policy Engine 对结果集字段做 allow/mask/deny
-> Audit Log Service 写入审计日志
-> 返回过滤后的响应
```

建议把“查数据库”和“字段授权”分成两个独立步骤，不要把授权逻辑散落在 Controller 或 Route 里。

## 面向当前项目的实施顺序

### 阶段 1：补齐基础代码骨架

目标：让当前仓库从“纯文档项目”变成“可承载治理逻辑的应用项目”。

实施项：

- 建立应用目录结构
- 增加配置加载模块
- 增加 Entra 登录和 Token 验证中间件
- 增加 SQL 访问基础模块
- 增加数据库迁移目录

完成标准：

1. 应用可以启动。
2. 用户可以完成登录。
3. 后端能拿到用户基础身份信息。
4. 后端能连通 Azure SQL。

### 阶段 2：落地标签同步

目标：把 Purview 元数据引入应用内部。

实施项：

- 新增 Purview API 客户端
- 新增标签同步任务
- 建立 `purview_asset_labels` 表
- 落地首次全量同步
- 增加同步日志和失败重试

完成标准：

1. 应用数据库中能查到表/列标签。
2. 至少 1 张 Azure SQL 业务表已同步到本地缓存。
3. 同步任务失败时有可见日志。

### 阶段 3：落地授权规则

目标：让标签和组之间形成可执行映射。

实施项：

- 建立 `purview_label_access_rules` 表
- 初始化规则数据
- 建立规则读取服务
- 增加规则优先级与启停控制

建议初始规则：

| 标签 | 组 | 动作 |
| --- | --- | --- |
| `General` | 所有登录用户 | `allow` |
| `Confidential` | `Sales-Allowed` | `mask` |
| `Highly Confidential` | `Privacy-Approved` | `deny` |

完成标准：

1. 规则可查询。
2. 规则可扩展。
3. 同一标签可映射多个组。

### 阶段 4：落地字段级授权引擎

目标：让应用真正开始按标签做差异化返回。

实施项：

- 新增字段级策略引擎
- 为结果集逐字段读取标签
- 根据用户组匹配规则
- 实现 `allow` / `mask` / `deny`
- 支持无标签字段默认策略

建议默认策略：

1. `General` 直接返回
2. `Confidential` 对未授权用户执行掩码
3. `Highly Confidential` 对未授权用户直接拒绝
4. 无标签字段先记录告警，并按项目风险偏好决定默认 `allow` 或 `mask`

完成标准：

1. 用户 A 与用户 B 访问同一个接口时，返回内容出现差异。
2. 差异来自字段级标签与组规则，而不是写死在接口里。

### 阶段 5：补齐审计与运维能力

目标：让方案可以被审计、排查和长期维护。

实施项：

- 新增 `data_access_audit_logs` 表
- 把请求 ID 注入每次授权决策
- 记录用户、组、字段、标签、动作、原因
- 为同步任务和授权失败增加告警
- 增加查询审计日志的后台接口或报表出口

完成标准：

1. 任意一次数据访问都能追溯。
2. 能回答“谁在什么时候因为什么规则看到了什么字段”。

## 应优先实现的 API / 中间件

如果后续开始写后端代码，建议优先做下面这些接口或中间件。

### 中间件

1. `auth-middleware`
   - 校验 Entra Token
   - 构造统一用户上下文

2. `group-resolver`
   - 从 Token 或 Graph 解析组
   - 返回标准化组列表

3. `authorization-middleware`
   - 为后续业务 Handler 提供授权服务上下文

### 后台任务

1. `label-sync-job`
   - 定时同步 Purview 标签

### 后端服务

1. `access-decision-service`
   - 输入：用户组、字段标签、规则
   - 输出：allow/mask/deny

2. `audit-log-service`
   - 统一写入审计日志

### 业务接口改造点

每个返回敏感字段的接口都要补一层字段裁决，而不是只在前端隐藏。

## 建议的环境变量

后续实现应用代码时，建议在现有 `.env.local` 基础上增加以下变量：

```dotenv
ENTRA_AUTHORITY=
ENTRA_AUDIENCE=
MICROSOFT_GRAPH_BASE_URL=https://graph.microsoft.com
PURVIEW_ACCOUNT_NAME=AIGovernDemoPurviewACC
PURVIEW_SCAN_DATA_SOURCE_NAME=
PURVIEW_LABEL_SYNC_INTERVAL_MINUTES=30
AUTHZ_DEFAULT_UNLABELED_POLICY=mask
AUDIT_LOG_ENABLED=true
```

## 开发任务拆分建议

为了方便后续排期，建议按下面方式拆任务：

1. 身份接入任务
   - Entra 登录
   - Token 校验
   - 组解析

2. Purview 集成任务
   - API 客户端
   - 标签同步
   - 标签缓存表

3. 授权引擎任务
   - 规则表
   - 授权服务
   - 掩码策略

4. 数据访问任务
   - SQL 查询封装
   - 字段级结果处理

5. 审计任务
   - 审计日志表
   - 审计写入
   - 报表查询

## POC 的最小验收标准

在当前项目阶段，建议先追求下面这组最小验收结果：

1. 至少 1 张 Azure SQL 业务表在 Purview 中有字段标签。
2. 应用能把这张表的字段标签同步到本地。
3. 至少存在 2 个 Entra 组，且用户 A 和 B 分属不同组。
4. 同一个接口返回同一条数据时，A 与 B 能看到不同字段。
5. 每次访问都能在审计日志中看到原因。

## 当前最建议的下一步

基于这个仓库现在的成熟度，最建议的下一步不是马上写完整应用，而是先做下面三件事：

1. 选定后端技术栈，例如 TypeScript、Python 或 C#。
2. 在仓库中建立最小应用骨架。
3. 先实现一个最小读接口，验证"标签同步 -> 规则映射 -> 字段裁决 -> 审计记录"这条链路。

如果这三步打通，后续扩展到更多表、更多接口、更多标签级别就会很顺。
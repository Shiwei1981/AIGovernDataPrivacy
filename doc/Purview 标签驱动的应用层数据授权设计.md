# Purview 标签驱动的应用层数据授权设计

## 文档目标

本文档定义一种在"数据库只认应用身份"前提下的可落地方案：

1. 使用 Microsoft Purview 为 Azure SQL 的表和列打标签。
2. 应用定期同步 Purview 中的标签元数据。
3. 应用基于当前登录用户的 Microsoft Entra 组做最终授权判断。
4. 应用在返回结果前执行字段级过滤、掩码或拒绝返回。
5. 应用记录可审计的授权决策日志。

本文档不改变当前系统的根约束：

1. 用户使用 Microsoft Entra ID 登录 Web App。
2. 用户身份不透传到 Azure SQL。
3. Web App 使用自己的应用身份访问数据库。

## 设计结论

在当前架构下，Purview 不负责直接替应用判定"用户 A 能不能看这个字段"。

Purview 在本方案中的角色是：

1. 提供统一的数据资产标签与敏感度元数据。
2. 为应用提供治理依据。
3. 让应用侧授权规则与企业数据治理口径保持一致。

应用在本方案中的角色是：

1. 读取当前登录用户的 Entra 组。
2. 读取或缓存 Purview 标签。
3. 按照"标签 -> 允许访问的 Entra 组"规则做最终裁决。
4. 对不允许访问的字段执行过滤、掩码或整行拒绝。

## High-Level 设计

### 核心组件

1. Microsoft Entra ID
   - 提供用户登录认证。
   - 提供用户所属组信息。
2. Web App
   - 承担最终授权决策。
   - 使用应用自己的 Client ID / Secret 访问 Azure SQL。
3. Purview
   - 存储 Azure SQL 资产、表、列的标签与分类信息。
4. Azure SQL Database
   - 存储业务数据。
   - 对应用来说只暴露一个共享的数据访问主体。
5. 应用内部授权规则表
   - 存储"标签 -> 允许访问的 Entra 组"映射。
6. 应用内部审计日志表
   - 记录每次授权判定的依据和结果。

### 设计原则

1. 身份源唯一：用户身份与组信息以 Entra 为准。
2. 治理源唯一：字段敏感度与标签以 Purview 为准。
3. 裁决点唯一：最终是否返回数据由应用决定。
4. 数据库最小改动：不要求把用户身份透传到 Azure SQL。
5. 审计闭环：每次允许或拒绝都可回溯。

## 调用链架构图

```mermaid
flowchart LR
    User[业务用户 A 或 B]
    Entra[Microsoft Entra ID]
    App[Web App / API]
    Cache[标签缓存与授权规则]
    Purview[Microsoft Purview]
    SQL[Azure SQL Database]
    Audit[授权审计日志]

    User -->|登录| Entra
    Entra -->|ID Token / Claims / Groups| App
    App -->|定时同步资产与列标签| Purview
    Purview -->|资产/列 -> 标签元数据| Cache
    App -->|读取标签规则| Cache
    App -->|应用身份访问| SQL
    SQL -->|返回原始数据| App
    App -->|字段过滤 / 掩码 / 拒绝| User
    App -->|记录决策依据| Audit
```

## 请求时序图

```mermaid
sequenceDiagram
    participant U as 用户
    participant E as Entra ID
    participant A as Web App
    participant R as 授权规则表/标签缓存
    participant S as Azure SQL
    participant L as 审计日志

    U->>E: 登录
    E-->>A: 返回用户身份与组 Claims
    A->>R: 查询字段标签与允许组规则
    A->>S: 使用应用身份查询业务数据
    S-->>A: 返回原始结果集
    A->>A: 按用户组 + 标签规则做字段级裁决
    A->>L: 写入允许/拒绝/掩码原因
    A-->>U: 返回过滤后的结果
```

## 关键数据流

### 数据流 1：标签同步

1. 数据治理管理员在 Purview 中维护 Azure SQL 的资产、表、列标签。
2. 应用启动时或后台定时任务调用 Purview API。
3. 应用把"资产 -> 表 -> 列 -> 标签"同步到本地缓存表。
4. 在线请求不直接依赖 Purview 实时可用性，而优先读取本地缓存。

### 数据流 2：用户访问

1. 用户通过 Entra ID 登录应用。
2. 应用从 Token Claims 或 Graph 查询中获取用户组。
3. 应用查询 Azure SQL 取得原始业务数据。
4. 应用对返回字段逐个匹配标签。
5. 应用根据授权规则判断用户所在组是否允许访问该标签。
6. 应用对不允许字段执行以下动作之一：
   - 不返回该字段
   - 返回掩码值
   - 拒绝整条记录或整个接口
7. 应用记录审计日志。

### 数据流 3：审计追踪

每次授权决策至少记录以下信息：

1. 用户 ID
2. 用户名或 UPN
3. 用户所属 Entra 组
4. 请求接口和资源标识
5. 字段名
6. 字段标签
7. 决策结果
8. 决策原因
9. 决策时间

## 授权模型

### 组的定义

本方案中的"组"默认指 Microsoft Entra ID 中的安全组或 Microsoft 365 组，不建议由应用单独发明另一套平行的主授权组。

推荐用法：

1. Entra 组负责定义谁有资格访问哪类敏感数据。
2. 应用内部角色可继续负责菜单、页面、租户、业务动作权限。

### 示例标签与组映射

| Purview 标签 | 含义 | 允许访问的 Entra 组 | 应用动作 |
| --- | --- | --- | --- |
| `General` | 普通业务数据 | 所有已登录用户 | 直接返回 |
| `Confidential` | 一般敏感数据 | `Sales-Allowed` | 非成员字段置空或掩码 |
| `Highly Confidential` | 高敏感数据 | `Privacy-Approved` | 非成员拒绝返回 |

### 建议的授权规则表

可以在应用数据库中维护一张规则表，例如：

| 字段 | 说明 |
| --- | --- |
| `id` | 主键 |
| `label_name` | Purview 标签名 |
| `allowed_group_id` | Entra 组 Object ID |
| `allowed_group_name` | Entra 组显示名 |
| `decision_mode` | `allow` / `mask` / `deny` |
| `mask_strategy` | `null` / `fixed_text` / `partial` |
| `enabled` | 规则是否生效 |
| `updated_at` | 最近更新时间 |

如果一个标签允许多个组访问，就为同一 `label_name` 建多条记录。

## 建议的数据模型

### 表 1：Purview 标签缓存表

建议表名：`purview_asset_labels`

| 字段 | 说明 |
| --- | --- |
| `asset_qualified_name` | Purview 资产唯一名 |
| `schema_name` | Schema 名 |
| `table_name` | 表名 |
| `column_name` | 列名 |
| `label_name` | 标签名 |
| `classification_names` | 分类列表，可 JSON 存储 |
| `source_updated_at` | Purview 中的更新时间 |
| `synced_at` | 本地同步时间 |

### 表 2：标签授权规则表

建议表名：`purview_label_access_rules`

| 字段 | 说明 |
| --- | --- |
| `id` | 主键 |
| `label_name` | 标签名 |
| `allowed_group_object_id` | Entra 组 Object ID |
| `allowed_group_name` | 组名 |
| `decision_mode` | `allow` / `mask` / `deny` |
| `mask_strategy` | 掩码策略 |
| `priority` | 规则优先级 |
| `enabled` | 是否启用 |
| `updated_by` | 规则更新人 |
| `updated_at` | 更新时间 |

### 表 3：授权审计日志表

建议表名：`data_access_audit_logs`

| 字段 | 说明 |
| --- | --- |
| `id` | 主键 |
| `request_id` | 请求追踪 ID |
| `user_object_id` | 用户 Object ID |
| `user_upn` | 用户登录名 |
| `group_ids` | 用户组列表，可 JSON 存储 |
| `resource_name` | 接口或资源名 |
| `table_name` | 表名 |
| `column_name` | 列名 |
| `label_name` | 标签名 |
| `decision` | `allow` / `mask` / `deny` |
| `reason` | 决策原因 |
| `created_at` | 日志时间 |

## 应用侧决策逻辑

### 决策顺序

推荐按以下顺序执行：

1. 识别当前用户。
2. 获取当前用户所属 Entra 组。
3. 确定本次接口会返回哪些表和字段。
4. 从本地标签缓存表读取字段标签。
5. 从授权规则表读取该标签允许的组。
6. 判断用户组是否命中允许规则。
7. 对每个字段做 `allow`、`mask` 或 `deny`。
8. 记录审计日志。

### 推荐的伪代码

```text
for each field in response_fields:
    label = getPurviewLabel(field)
    if label is empty:
        apply default policy
        continue

    rules = getRulesByLabel(label)
    if user.groups intersects rules.allowed_groups:
        allow(field)
    else if rules.decision_mode == mask:
        mask(field)
    else:
        deny(field or whole response)

writeAuditLog(user, field, label, decision, reason)
```

## 默认策略建议

为了避免未标记字段成为漏口，建议明确默认策略，不要依赖隐式行为。

推荐选项：

1. 保守型：无标签字段默认按 `Confidential` 处理。
2. 平衡型：无标签字段默认允许，但必须记录告警日志。
3. 严格型：无标签字段默认拒绝对外返回。

对于 POC 阶段，更实用的做法通常是：

1. `General` 直接返回。
2. `Confidential` 默认掩码。
3. `Highly Confidential` 默认拒绝。
4. 无标签字段记录告警并临时按 `General` 或 `Confidential` 处理，由项目治理要求决定。

## Purview API 使用建议

### 使用方式

应用不要在每个在线请求中直接调用 Purview API 判权，而应把 Purview 当成标签源。

推荐模式：

1. 启动时全量同步。
2. 定时任务增量同步。
3. 在线请求只查本地缓存。

### 原因

1. 在线请求直接依赖 Purview 会增加时延。
2. Purview API 抖动会影响业务接口稳定性。
3. 本地缓存更利于审计、回放和授权版本管理。

## 与 Endpoint DLP 的关系

本方案不依赖 Endpoint DLP 完成应用内 A/B 差异化可见性控制。

Endpoint DLP 可以作为补充控制，适合处理：

1. 复制
2. 粘贴
3. 打印
4. 上传
5. 本地外传

但它不负责控制你的 Web App 后端是否把数据返回给用户。

## 非目标与边界

以下能力不在本方案范围内：

1. 不让 Azure SQL 直接按最终业务用户区分权限。
2. 不依赖 Purview 原生数据面策略直接完成 A/B 应用内裁决。
3. 不通过 Endpoint DLP 阻止应用后端返回数据。

这份设计的重点是：在不改变数据库访问身份模型的前提下，把 Purview 的治理标签引入到应用层授权。

## 实施阶段建议

### 第一阶段：治理最小闭环

1. 为 1 到 2 张关键业务表完成 Purview 扫描和字段标签。
2. 建立 2 到 3 个 Entra 组，例如：
   - `Sales-Allowed`
   - `Privacy-Approved`
   - `General-Readers`
3. 在应用中建立标签缓存表、规则表、审计日志表。
4. 在 1 个读接口上落地字段级过滤。

### 第二阶段：稳定化

1. 增加定时同步任务。
2. 增加缓存失效和回滚策略。
3. 增加审计报表。
4. 明确无标签字段默认策略。

### 第三阶段：扩展治理覆盖面

1. 扩大到更多表和字段。
2. 引入更多标签级别和掩码策略。
3. 与审批流程或管理后台集成。

## 最终建议

在当前系统约束下，最实用且风险最低的方案是：

1. Purview 负责标签与治理口径。
2. Entra 组负责人员分组。
3. 应用内部规则表负责把标签映射到允许访问的组。
4. 应用在返回结果前做最终字段级授权。
5. 审计日志确保每次允许、掩码、拒绝都可以解释。

这条路线不会破坏现有"数据库只认应用身份"架构，同时又能实现用户 A 与用户 B 的可见性差异。

如果你需要继续往落地实施推进，可进一步参考：[Purview 应用层数据授权实施清单.md](./Purview%20应用层数据授权实施清单.md)
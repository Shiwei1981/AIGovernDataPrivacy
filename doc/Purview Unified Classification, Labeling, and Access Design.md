# Purview Unified Classification, Labeling, and Native Access Design

## 1. Purpose

This document defines a governance design that uses only native capabilities in:

1. Microsoft Purview
2. Microsoft Entra ID
3. Azure SQL Database
4. Other Azure-native services already in scope, such as Azure Web App and Microsoft 365 protection features

This design explicitly avoids:

1. a custom governance database
2. a custom policy service
3. an application-side rule engine that interprets `classification -> group -> decision`

## 2. Hard Constraint

The Azure Web App can call Microsoft Purview APIs to read classifications and labels, but the Web App should **not** be the place that decides:

- who can see customer info
- who can see sales value
- who can see log data

That decision must be configured and enforced by native platform controls.

## 3. Native Capability Boundary

### 3.1 What Purview can do well

Purview is the native control plane for:

1. data discovery
2. classification
3. sensitivity labels
4. Microsoft 365 DLP / Audit / Activity Explorer integration

### 3.2 What Purview cannot do for this requirement

Purview does **not** provide a native Azure SQL feature that says:

> if column classification is `customer info`, allow only `SalesGroup`; otherwise deny

at column level, with that rule automatically enforced for a shared application identity.

### 3.3 What Azure SQL can do natively

Azure SQL can natively enforce:

1. Microsoft Entra authentication
2. Microsoft Entra group-based database principals
3. object permissions on tables, views, procedures, and columns
4. Dynamic Data Masking (DDM)
5. stored procedure and view-based data exposure

Therefore, for real field visibility control, the enforcement point must be **Azure SQL**, not Purview.

## 4. Critical Design Decision

If the Web App connects to Azure SQL with **one shared SPN**, Azure SQL only sees the application identity and cannot distinguish:

- SalesGroup user
- ITGroup user
- MarketingGroup user

So under a shared SPN model, native Azure SQL cannot enforce your group-based visibility matrix.

**Conclusion:** if you want the Web App to stop acting as the policy decision point, the database access model must change from **shared SPN** to **user-delegated access** such as Microsoft Entra delegated token / On-Behalf-Of (OBO).

## 5. Target Governance Model

### 5.1 Six governance classifications

Going forward, the governance model should use these six top-level Purview classifications directly:

| Classification | Meaning |
| --- | --- |
| `aigovern.customer_info` | customer names, contacts, addresses, email, phone, company |
| `aigovern.employee_info` | employee names, employee email, employee profile data |
| `aigovern.product_info` | product catalog and product business data |
| `aigovern.sales_value` | amount, price, revenue, subtotal, total due |
| `aigovern.sales_info` | non-value sales context, process, region, channel, metadata |
| `aigovern.log_info` | AI prompts, AI outputs, logs, traces, audit payloads |

The existing granular classifications can remain during transition, but governed columns should also carry one of the six top-level governance classifications.

### 5.2 Sensitivity labels

| Sensitivity label | Applied to |
| --- | --- |
| `General` | employee info |
| `Confidential` | sales info, product info |
| `Highly Confidential` | customer info, sales value, log info |

### 5.3 Entra groups

Current group set:

- `ITGroup`
- `MarketingGroup`
- `HRGroup`
- `ProductGroup`
- `ServicesGroup`
- `SalesGroup`

### 5.4 Access matrix

| Classification | SalesGroup | ITGroup | MarketingGroup | HRGroup | ProductGroup | ServicesGroup |
| --- | --- | --- | --- | --- | --- | --- |
| customer info | Allow | Deny | Deny | Deny | Deny | Deny |
| employee info | Allow | Allow | Allow | Allow | Allow | Allow |
| product info | Allow | Allow | Allow | Allow | Allow | Allow |
| sales value | Allow | Deny | Deny | Deny | Deny | Deny |
| sales info | Allow | Allow | Allow | Allow | Allow | Allow |
| log info | Deny | Allow | Deny | Deny | Deny | Deny |

## 6. Where Each Relationship Is Configured

| Relationship | Native system of record | How it changes |
| --- | --- | --- |
| Column -> classification | Microsoft Purview Data Map | scan result or manual classification edit |
| Classification -> label | Microsoft Purview Information Protection governance model | label publishing and governance convention |
| User -> group | Microsoft Entra ID | group membership |
| Group -> data access | Azure SQL Database | `CREATE USER FROM EXTERNAL PROVIDER`, roles, `GRANT`, `DENY`, views, procedures, DDM |

This is the key redesign:

- **Purview owns metadata**
- **Entra owns subjects**
- **Azure SQL owns enforcement**

## 7. Recommended Native Enforcement Pattern

### 7.1 Authentication

1. User signs in to Azure Web App with Microsoft Entra ID
2. Web App acquires a delegated Azure SQL token for that user through OBO
3. Azure SQL sees the real Entra identity or effective Entra principal

### 7.2 Database principals

In Azure SQL:

1. create Entra users for the required groups
2. optionally create database roles
3. add group principals to the matching roles

Typical pattern:

```sql
CREATE USER [SalesGroup] FROM EXTERNAL PROVIDER;
CREATE USER [ITGroup] FROM EXTERNAL PROVIDER;
CREATE USER [MarketingGroup] FROM EXTERNAL PROVIDER;
CREATE USER [HRGroup] FROM EXTERNAL PROVIDER;
CREATE USER [ProductGroup] FROM EXTERNAL PROVIDER;
CREATE USER [ServicesGroup] FROM EXTERNAL PROVIDER;
GO

CREATE ROLE customer_info_reader;
CREATE ROLE employee_info_reader;
CREATE ROLE product_info_reader;
CREATE ROLE sales_value_reader;
CREATE ROLE sales_info_reader;
CREATE ROLE log_info_reader;
GO

ALTER ROLE customer_info_reader ADD MEMBER [SalesGroup];
ALTER ROLE sales_value_reader ADD MEMBER [SalesGroup];
ALTER ROLE log_info_reader ADD MEMBER [ITGroup];
GO
```

### 7.3 Object design

Do not grant broad access to base tables. Instead:

1. keep base tables tightly controlled
2. expose approved views or stored procedures for each use case
3. grant access to those views or procedures by Entra-backed role

Examples:

1. a sales view can expose customer columns and sales amount
2. a general employee view can expose employee info, product info, and sales info
3. an IT-only log view can expose log content

### 7.4 Field-level control

Use one of these native SQL patterns:

1. **Views**: preferred when you need clear, stable allowed column sets
2. **Column-level GRANT/DENY**: acceptable for simple cases
3. **Dynamic Data Masking**: use when a group may query the object but should see masked values

For your model, views are the cleanest design.

## 8. Why This Is Better Than an App-Side Rule Engine

Under this design:

1. the access matrix is configured in Azure SQL permissions, not hardcoded in the Web App
2. group membership is configured in Entra, not inside the app
3. classifications and labels are configured in Purview, not inside the app
4. the Web App becomes a caller, not the policy brain

## 9. What the Web App Still Does

The Web App can still:

1. call Purview APIs to show classifications in UI
2. call Purview or M365-related APIs for governance display
3. call fixed SQL views or stored procedures
4. apply deterministic prompt minimization before sending data to Azure OpenAI

But it should **not** implement the access matrix itself.

## 10. Important Limitation

If you keep the current architecture where the Web App always connects to Azure SQL with one shared SPN:

1. Azure SQL cannot natively distinguish end users
2. Purview cannot natively enforce your group-by-classification matrix at Azure SQL column level
3. some application-side policy logic becomes unavoidable

So there are only two honest options:

1. **Change to delegated/OBO SQL access** and let Azure SQL enforce access natively
2. **Keep shared SPN** and accept that the Web App becomes the enforcement point

There is no third native Microsoft feature today that stores a classification-to-group matrix, exposes it as a simple policy API, and automatically enforces it on Azure SQL column access for a shared application identity.

## 11. Role of Purview Policies

Purview Data Owner Policies can still be useful, but only as a coarse-grained control for Azure SQL read access at server, database, or table/view scope where supported.

They are **not** the right native mechanism for your required column-category visibility model.

## 12. Recommended Next Step

1. standardize the six top-level Purview classifications
2. publish the three sensitivity labels
3. redesign Azure SQL access from shared SPN to user-delegated/OBO
4. expose governed SQL views/procedures by category or scenario
5. grant those SQL objects to Entra groups
6. let the Web App call only those governed SQL objects

---

# Purview 统一分类、标签与原生访问控制设计

## 1. 文档目的

本文档定义一套只使用以下原生能力的治理设计：

1. Microsoft Purview
2. Microsoft Entra ID
3. Azure SQL Database
4. 已在范围内的 Azure 原生服务，例如 Azure Web App 与 Microsoft 365 保护能力

本设计明确避免：

1. 自定义治理数据库
2. 自定义策略服务
3. 在 Azure Web App 中实现 `classification -> group -> decision` 的规则引擎

## 2. 硬约束

Azure Web App 可以调用 Microsoft Purview API 读取 classification 和 label，但 Azure Web App **不应该**负责决定：

- 谁能看客户信息
- 谁能看销售金额
- 谁能看日志信息

这些决策必须由平台原生控制点来配置和执行。

## 3. 原生能力边界

### 3.1 Purview 擅长的事情

Purview 是原生的治理控制面，适合做：

1. 数据发现
2. 数据分类
3. 敏感度标签
4. Microsoft 365 DLP / Audit / Activity Explorer 集成

### 3.2 Purview 不能直接完成的事情

Purview **不能**直接提供这样一个 Azure SQL 原生能力：

> 如果某列是 `customer info`，则只允许 `SalesGroup`；否则拒绝

并且在“共享应用身份连接数据库”的前提下，对列级访问自动生效。

### 3.3 Azure SQL 能原生完成的事情

Azure SQL 原生支持：

1. Microsoft Entra 身份认证
2. 基于 Microsoft Entra 组的数据库主体
3. 表、视图、存储过程、列级权限
4. Dynamic Data Masking（DDM）
5. 基于视图 / 存储过程的数据暴露模型

所以，真正的字段可见性控制，执行点必须是 **Azure SQL**，不是 Purview。

## 4. 关键设计决策

如果 Azure Web App 用 **单一共享 SPN** 连接 Azure SQL，那么 Azure SQL 看到的永远只有应用身份，无法区分：

- SalesGroup 用户
- ITGroup 用户
- MarketingGroup 用户

因此，在共享 SPN 模型下，Azure SQL 无法原生执行你这套按组可见性矩阵。

**结论：** 如果你希望 Azure Web App 不再自己当“裁决器”，数据库访问模式就必须从 **共享 SPN** 改成 **用户委托访问**，例如 Microsoft Entra delegated token / OBO。

## 5. 目标治理模型

### 5.1 六类治理 classification

后续治理模型应直接使用以下六个顶层 Purview classification：

| Classification | 含义 |
| --- | --- |
| `aigovern.customer_info` | 客户姓名、联系人、地址、邮箱、电话、公司名 |
| `aigovern.employee_info` | 员工姓名、员工邮箱、员工画像数据 |
| `aigovern.product_info` | 产品目录与产品业务数据 |
| `aigovern.sales_value` | 金额、价格、营收、小计、总额 |
| `aigovern.sales_info` | 非金额型销售上下文、流程、区域、渠道、元数据 |
| `aigovern.log_info` | AI prompt、AI output、日志、trace、审计载荷 |

现有更细粒度的 classification 在过渡期可以保留，但受治理的列应同时带上这六类之一。

### 5.2 敏感度标签

| 敏感度标签 | 对应数据 |
| --- | --- |
| `General` | 员工信息 |
| `Confidential` | 销售信息、产品信息 |
| `Highly Confidential` | 客户信息、销售金额、日志信息 |

### 5.3 Entra 组

当前组列表：

- `ITGroup`
- `MarketingGroup`
- `HRGroup`
- `ProductGroup`
- `ServicesGroup`
- `SalesGroup`

### 5.4 访问矩阵

| Classification | SalesGroup | ITGroup | MarketingGroup | HRGroup | ProductGroup | ServicesGroup |
| --- | --- | --- | --- | --- | --- | --- |
| customer info | Allow | Deny | Deny | Deny | Deny | Deny |
| employee info | Allow | Allow | Allow | Allow | Allow | Allow |
| product info | Allow | Allow | Allow | Allow | Allow | Allow |
| sales value | Allow | Deny | Deny | Deny | Deny | Deny |
| sales info | Allow | Allow | Allow | Allow | Allow | Allow |
| log info | Deny | Allow | Deny | Deny | Deny | Deny |

## 6. 各种关系应该配置在哪里

| 关系 | 原生系统 | 变更方式 |
| --- | --- | --- |
| 列 -> classification | Microsoft Purview Data Map | 扫描结果或手工编辑 |
| classification -> label | Microsoft Purview Information Protection 治理模型 | 标签发布与治理约定 |
| 用户 -> 组 | Microsoft Entra ID | 组成员关系 |
| 组 -> 数据访问 | Azure SQL Database | `CREATE USER FROM EXTERNAL PROVIDER`、角色、`GRANT`、`DENY`、视图、存储过程、DDM |

这次重构的核心是：

- **Purview 负责元数据**
- **Entra 负责主体**
- **Azure SQL 负责执行**

## 7. 推荐的原生执行模式

### 7.1 身份认证

1. 用户通过 Microsoft Entra ID 登录 Azure Web App
2. Azure Web App 通过 OBO 为该用户获取 Azure SQL delegated token
3. Azure SQL 能看到真实的 Entra 用户或有效主体

### 7.2 数据库主体

在 Azure SQL 中：

1. 为需要的 Entra 组创建数据库用户
2. 可选地创建数据库角色
3. 把对应组加入角色

典型模式：

```sql
CREATE USER [SalesGroup] FROM EXTERNAL PROVIDER;
CREATE USER [ITGroup] FROM EXTERNAL PROVIDER;
CREATE USER [MarketingGroup] FROM EXTERNAL PROVIDER;
CREATE USER [HRGroup] FROM EXTERNAL PROVIDER;
CREATE USER [ProductGroup] FROM EXTERNAL PROVIDER;
CREATE USER [ServicesGroup] FROM EXTERNAL PROVIDER;
GO

CREATE ROLE customer_info_reader;
CREATE ROLE employee_info_reader;
CREATE ROLE product_info_reader;
CREATE ROLE sales_value_reader;
CREATE ROLE sales_info_reader;
CREATE ROLE log_info_reader;
GO

ALTER ROLE customer_info_reader ADD MEMBER [SalesGroup];
ALTER ROLE sales_value_reader ADD MEMBER [SalesGroup];
ALTER ROLE log_info_reader ADD MEMBER [ITGroup];
GO
```

### 7.3 对象设计

不要直接给基础表大范围授权。更推荐：

1. 基础表严格收口
2. 通过受控视图或存储过程暴露允许的数据集
3. 只把这些视图或存储过程授权给对应 Entra 组角色

例如：

1. Sales 视图可暴露客户字段和销售金额
2. 通用员工视图可暴露员工信息、产品信息和销售信息
3. IT 日志视图只暴露日志相关字段

### 7.4 字段级控制

优先使用以下 SQL 原生模式：

1. **Views**：最适合清晰、稳定的允许列集合
2. **列级 GRANT / DENY**：适合简单情况
3. **Dynamic Data Masking**：适合对象可查询，但部分组只能看到掩码值

对你当前这套模型，**视图** 是最干净的方案。

## 8. 为什么这比应用层规则引擎更合适

在这个设计下：

1. 访问矩阵配置在 Azure SQL 权限里，而不是写死在 Azure Web App
2. 组成员关系配置在 Entra 中，而不是放在应用里
3. classification 与 label 配置在 Purview 中，而不是放在应用里
4. Azure Web App 只是调用者，不是策略大脑

## 9. Azure Web App 仍然可以做什么

Azure Web App 仍然可以：

1. 调用 Purview API，在 UI 中显示 classification
2. 调用 Purview 或 M365 相关 API 展示治理信息
3. 调用固定的 SQL 视图或存储过程
4. 在发给 Azure OpenAI 前执行固定的 prompt 最小化

但它不应该自己实现访问矩阵。

## 10. 重要限制

如果你坚持保留“Azure Web App 永远用一个共享 SPN 连 Azure SQL”这个架构：

1. Azure SQL 无法原生区分最终用户
2. Purview 也无法在 Azure SQL 列级原生执行你要的按分类分组矩阵
3. 应用侧策略逻辑将不可避免

因此，只有两条诚实的路线：

1. **改成 delegated / OBO 访问 Azure SQL**，让 Azure SQL 原生执行权限
2. **继续用共享 SPN**，那就必须接受 Azure Web App 成为执行点

目前没有第三个微软原生能力，能够把“classification -> group”矩阵作为简单策略 API 提供出来，并且自动对“共享应用身份访问 Azure SQL 的列级访问”生效。

## 11. Purview Policies 的角色

Purview Data Owner Policies 仍然可以用，但只适合做 Azure SQL 在 server、database、table/view 范围的粗粒度读权限控制。

它**不适合**承载你要求的列分类可见性模型。

## 12. 推荐下一步

1. 统一六个顶层 Purview classification
2. 发布三个 sensitivity label
3. 把 Azure SQL 访问从共享 SPN 调整为用户委托 / OBO
4. 按分类或按场景暴露受治理的 SQL views / procedures
5. 把这些 SQL 对象授权给对应 Entra 组
6. Azure Web App 只调用这些受治理对象

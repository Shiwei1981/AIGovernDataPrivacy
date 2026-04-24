# Purview SQL 数据分类、标签与原生访问控制实施手册

## 文档目的

本文档用于指导你完成与 Azure SQL 相关的原生治理实施，范围限定在：

1. Microsoft Purview
2. Microsoft Entra ID
3. Azure SQL Database
4. Azure Web App

这份手册的核心原则是：

1. **Purview 负责发现、分类、标签**
2. **Entra ID 负责用户和组**
3. **Azure SQL 负责真实访问控制**
4. **Azure Web App 不承担 classification -> group -> decision 的规则引擎**

## 先说结论

如果 Azure Web App 始终使用一个共享 SPN 连接 Azure SQL，那么 Azure SQL 无法看到真实用户，也就无法原生执行：

- 客户信息仅 SalesGroup 可见
- 日志信息仅 ITGroup 可见

所以，若你要实现“规则不在应用中判断”，就必须把 Azure SQL 访问模式调整为 **Microsoft Entra delegated / OBO**，让 Azure SQL 能看到最终用户身份。

## 当前目标

完成后，你应达到以下结果：

1. Azure SQL 已注册到 Purview Data Map
2. 关键表列已完成系统分类和手工补齐
3. Purview 中统一采用六个顶层治理 classification
4. Purview 中建立三层敏感度标签
5. Entra 组与 Azure SQL 原生权限已经对接
6. Azure Web App 可以只调用受治理的 SQL 视图或存储过程，而不自己判断权限矩阵

## 门户版本说明

推荐同时使用两个入口：

1. 新 portal：`https://purview.microsoft.com/`
2. governance/classic portal：`https://web.purview.azure.com/`

使用原则：

1. **资产浏览、结果查看、目录搜索**：优先新 portal
2. **Integration Runtime、Managed Private Endpoint、扫描网络配置**：优先 governance/classic portal

## 前置条件

开始前请确认：

1. Purview account 已初始化完成
2. Azure SQL Database 已存在
3. Azure SQL 使用 Private Endpoint
4. 你可使用 Microsoft Entra 管理员身份连接 Azure SQL
5. Purview Managed VNet IR 已可创建

## Step 1：确认 Purview account

1. 打开 Azure Portal
2. 进入 Microsoft Purview account
3. 记下 Purview account 名称、subscription、resource group、region
4. 从 Azure Portal 打开 Purview portal 或 governance portal

## Step 2：建立 Purview 到 Azure SQL 的私网扫描路径

### 2.1 创建 Managed VNet IR

1. 打开 governance/classic portal
2. 进入 `Data Map > Integration runtimes`
3. 点击 `+ New`
4. 选择 `Azure`
5. 填写 IR 名称、Region、Managed VNet 名称
6. 点击 `Create`
7. 等待状态从 `Initializing` 变为 `Running`

### 2.2 审批 Purview 相关 private endpoints

1. 在 Azure Portal 中找到 Purview account 和其托管存储的 `Private endpoint connections`
2. 对待审批连接逐一执行 `Approve`
3. 回到 Purview 确认相关项都已可用

### 2.3 为 Azure SQL 创建 Managed Private Endpoint

1. 打开 governance/classic portal
2. 进入 `Management > Managed private endpoints`
3. 点击 `+ New`
4. 数据源类型选择 `Azure SQL Database`
5. 选择目标 SQL 资源和目标 Managed VNet
6. 点击 `Create`

### 2.4 在 Azure Portal 审批 Azure SQL 的 Managed Private Endpoint

1. 打开 Azure Portal
2. 进入目标 Azure SQL Server
3. 打开 `Private endpoint connections`
4. 找到来自 Purview 的连接
5. 点击 `Approve`

### 2.5 回到 Purview 确认状态

1. 在 `Data Map > Integration runtimes` 中确认 IR 为 `Running`
2. 在 `Management > Managed private endpoints` 中确认 Azure SQL 对应 endpoint 为 `Approved`

## Step 3：给 Purview 扫描身份最小权限

### 3.1 Azure 资源读权限

1. 打开 Azure SQL Server 或 Azure SQL Database
2. 进入 `Access control (IAM)`
3. 点击 `Add role assignment`
4. 授予 Purview account 的 system-assigned managed identity `Reader`

### 3.2 数据库读取权限

用 Microsoft Entra 管理员连接数据库，执行：

```sql
CREATE USER [<PurviewAccountName>] FROM EXTERNAL PROVIDER;
GO
EXEC sp_addrolemember 'db_datareader', [<PurviewAccountName>];
GO
```

## Step 4：在 Purview 注册 Azure SQL 数据源

1. 打开 Purview portal
2. 进入 `Data Map > Sources`
3. 进入目标 collection
4. 点击 `Register`
5. 数据源类型选择 `Azure SQL Database`
6. 填写 Name、subscription、server name、collection
7. 点击 `Apply`

## Step 5：统一六类治理 classification

后续治理请直接使用以下六个顶层 classification：

1. `aigovern.customer_info`
2. `aigovern.employee_info`
3. `aigovern.product_info`
4. `aigovern.sales_value`
5. `aigovern.sales_info`
6. `aigovern.log_info`

说明：

1. 现有细粒度 classification 可暂时保留
2. 但受治理的关键列，建议同时补一个六类中的顶层 classification
3. 不再新增新的同义细分类变体

## Step 6：创建扫描

1. 回到 `Data Map > Sources`
2. 找到注册好的 Azure SQL 数据源
3. 点击 `New Scan`
4. 选择：
   - Credential：`System-assigned managed identity`
   - Integration runtime：Managed VNet IR
5. 点击 `Test connection`
6. 成功后点击 `Continue`

## Step 7：限定扫描范围并选择分类规则

1. 在 `Scope` 页面，只勾选本轮需要的数据库、schema、表
2. 在 `Scan rule set` 页面，优先使用 system default 或自定义 rule set
3. 地址和姓名类规则建议优先包含：
   - `Person's Name`
   - `Person's Address`
   - `City Name`
   - `Country Name`
   - `U.S. States`
   - `U.S. ZipCode`
4. `Trigger` 选择 `Run once`
5. 点击 `Save and run`

说明：

1. 拆分式地址字段自动识别本来就不稳定
2. 多国家数据会降低 `StateProvince`、`PostalCode` 等列的自动命中率

## Step 8：查看扫描结果

1. 回到数据源，点击 `View details`
2. 等待扫描结束
3. 记录：
   - 扫描到多少 assets
   - 是否存在 `Completed with exceptions`
4. 打开目标表
5. 打开 `Schema`
6. 查看每列的 `Classifications`

说明：

1. Purview UI 不一定直接给出“已分类 columns 总数”
2. 更可靠的方式是进入关键表的 `Schema` 逐列确认

## Step 9：手工补齐治理 classification

对系统没有稳定识别出来、但业务必须治理的字段，手工补齐 classification。

### 操作路径

1. 打开目标表
2. 点击 `Edit`
3. 进入 `Schema`
4. 找到目标列
5. 点击 `Add a classification`
6. 选择目标 classification
7. 点击 `Save`

### 当前项目建议

| 字段示例 | 推荐 classification |
| --- | --- |
| `CustomerName` | `aigovern.customer_info` |
| `ContactName` | `aigovern.customer_info` |
| `AddressLine1` / `AddressLine2` | `aigovern.customer_info` |
| `City` / `StateProvince` / `CountryRegion` / `PostalCode` | `aigovern.customer_info` |
| 员工姓名 / 员工邮箱 | `aigovern.employee_info` |
| 产品字段 | `aigovern.product_info` |
| 销售金额字段 | `aigovern.sales_value` |
| 非金额型销售字段 | `aigovern.sales_info` |
| LLM 输入输出、治理日志字段 | `aigovern.log_info` |

## Step 10：在 Information Protection 中建立三层标签

为了支持后续邮件 DLP、Activity Explorer、Audit，请建立统一标签：

1. `General`
2. `Confidential`
3. `Highly Confidential`

建议映射：

| Classification | Sensitivity label |
| --- | --- |
| `aigovern.customer_info` | Highly Confidential |
| `aigovern.employee_info` | General |
| `aigovern.product_info` | Confidential |
| `aigovern.sales_value` | Highly Confidential |
| `aigovern.sales_info` | Confidential |
| `aigovern.log_info` | Highly Confidential |

## Step 11：确认 Entra 组结构

当前已知 Security Group：

1. `ITGroup`
2. `MarketingGroup`
3. `HRGroup`
4. `ProductGroup`
5. `ServicesGroup`
6. `SalesGroup`

当前目标权限矩阵：

| Classification | 允许组 |
| --- | --- |
| customer info | `SalesGroup` |
| employee info | 全部组 |
| product info | 全部组 |
| sales value | `SalesGroup` |
| sales info | 全部组 |
| log info | `ITGroup` |

## Step 12：把权限矩阵落到 Azure SQL 原生权限

这一步是本设计的关键。

### 12.1 原则

1. 不在 Azure Web App 中写 `classification -> group -> decision`
2. 不额外开发独立治理系统
3. 权限矩阵落到 Azure SQL 原生对象与权限中

### 12.2 必须先调整身份模式

如果你要让 SQL 原生执行上面的矩阵，Azure Web App 必须改为：

1. 用户先用 Microsoft Entra ID 登录 Web App
2. Web App 通过 OBO 为该用户获取 Azure SQL token
3. Web App 用该 delegated token 访问 Azure SQL

如果继续使用单一共享 SPN，这一步无法成立。

### 12.3 在 Azure SQL 中创建 Entra 组用户

用 Microsoft Entra 管理员连接 Azure SQL，执行：

```sql
CREATE USER [SalesGroup] FROM EXTERNAL PROVIDER;
CREATE USER [ITGroup] FROM EXTERNAL PROVIDER;
CREATE USER [MarketingGroup] FROM EXTERNAL PROVIDER;
CREATE USER [HRGroup] FROM EXTERNAL PROVIDER;
CREATE USER [ProductGroup] FROM EXTERNAL PROVIDER;
CREATE USER [ServicesGroup] FROM EXTERNAL PROVIDER;
GO
```

### 12.4 创建数据库角色

```sql
CREATE ROLE customer_info_reader;
CREATE ROLE employee_info_reader;
CREATE ROLE product_info_reader;
CREATE ROLE sales_value_reader;
CREATE ROLE sales_info_reader;
CREATE ROLE log_info_reader;
GO
```

### 12.5 绑定组到角色

```sql
ALTER ROLE customer_info_reader ADD MEMBER [SalesGroup];
ALTER ROLE employee_info_reader ADD MEMBER [SalesGroup];
ALTER ROLE employee_info_reader ADD MEMBER [ITGroup];
ALTER ROLE employee_info_reader ADD MEMBER [MarketingGroup];
ALTER ROLE employee_info_reader ADD MEMBER [HRGroup];
ALTER ROLE employee_info_reader ADD MEMBER [ProductGroup];
ALTER ROLE employee_info_reader ADD MEMBER [ServicesGroup];

ALTER ROLE product_info_reader ADD MEMBER [SalesGroup];
ALTER ROLE product_info_reader ADD MEMBER [ITGroup];
ALTER ROLE product_info_reader ADD MEMBER [MarketingGroup];
ALTER ROLE product_info_reader ADD MEMBER [HRGroup];
ALTER ROLE product_info_reader ADD MEMBER [ProductGroup];
ALTER ROLE product_info_reader ADD MEMBER [ServicesGroup];

ALTER ROLE sales_value_reader ADD MEMBER [SalesGroup];

ALTER ROLE sales_info_reader ADD MEMBER [SalesGroup];
ALTER ROLE sales_info_reader ADD MEMBER [ITGroup];
ALTER ROLE sales_info_reader ADD MEMBER [MarketingGroup];
ALTER ROLE sales_info_reader ADD MEMBER [HRGroup];
ALTER ROLE sales_info_reader ADD MEMBER [ProductGroup];
ALTER ROLE sales_info_reader ADD MEMBER [ServicesGroup];

ALTER ROLE log_info_reader ADD MEMBER [ITGroup];
GO
```

### 12.6 用视图或存储过程暴露允许列

推荐做法：

1. 基础表不直接给广泛权限
2. 为不同分类或不同场景建立受控 `VIEW` / `PROCEDURE`
3. 只把允许列放进这些对象
4. 把权限授给对应角色

举例：

1. `vw_sales_customer_full`：给 Sales，看客户信息和销售金额
2. `vw_business_general`：给所有组，看员工信息、产品信息、销售信息
3. `vw_it_logs`：给 IT，看日志字段

### 12.7 授权这些对象

```sql
GRANT SELECT ON OBJECT::dbo.vw_sales_customer_full TO customer_info_reader;
GRANT SELECT ON OBJECT::dbo.vw_sales_customer_full TO sales_value_reader;
GRANT SELECT ON OBJECT::dbo.vw_business_general TO employee_info_reader;
GRANT SELECT ON OBJECT::dbo.vw_business_general TO product_info_reader;
GRANT SELECT ON OBJECT::dbo.vw_business_general TO sales_info_reader;
GRANT SELECT ON OBJECT::dbo.vw_it_logs TO log_info_reader;
GO
```

### 12.8 如需“看得见但看不全”，再加 DDM

如果某些场景不是完全 deny，而是只想显示部分值，可再考虑 Dynamic Data Masking。

但对你当前这套矩阵，优先级更高的方案仍然是：

1. 视图裁剪列
2. 组授权视图

## Step 13：让 Azure Web App 只调用受治理 SQL 对象

完成 Step 12 后，Azure Web App 的职责应变为：

1. 用户登录 Entra
2. Web App 为用户换取 Azure SQL delegated token
3. Web App 只调用受治理的视图或存储过程
4. Azure SQL 根据 Entra 组自动决定是否允许访问

此时，Azure Web App 不再保存那张权限判断表，也不再自己裁决。

## Step 14：为后续邮件 DLP 做准备

如果后面要做邮件内容追踪、DLP、Activity Explorer，请继续推进：

1. 发布三层敏感度标签
2. 在 M365 / Purview 中配置 DLP policy
3. 验证事件进入：
   - Purview Audit
   - Activity Explorer

## 推荐执行顺序

1. 完成 SQL 扫描与手工补分类
2. 统一六类顶层 classification
3. 建立三层 sensitivity labels
4. 确认 Entra groups
5. 把 Azure SQL 访问从共享 SPN 改为 delegated / OBO
6. 在 Azure SQL 中配置组、角色、视图、权限
7. 让 Azure Web App 只调用受治理 SQL 对象
8. 再继续邮件 DLP、Audit、Dashboard 场景

## 关联设计文档

- [Purview Unified Classification, Labeling, and Access Design.md](./Purview%20Unified%20Classification%2C%20Labeling%2C%20and%20Access%20Design.md)

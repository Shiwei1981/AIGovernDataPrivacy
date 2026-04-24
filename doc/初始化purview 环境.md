# 初始化 Purview 环境

## 文档目的

本文档用于指导你在当前 Azure Subscription 和 Microsoft Entra tenant 中，手动完成 Microsoft Purview 的基础初始化。

本文档只覆盖 Purview 环境初始化本身，不包含后续的数据源接入，例如 Azure SQL Database、Blob Storage、M365 标签、DLP 或扫描规则配置。

## 当前项目可直接复用的配置

本仓库的 `.env.local` 已经保存了初始化所需的大部分配置，手动初始化时可直接参考以下变量：

- `AZ_SUBSCRIPTION_ID`
- `AZ_RESOURCE_GROUP`
- `AZ_LOCATION`
- `AZ_DEPLOY_TENANT_ID`
- `AZ_DEPLOY_CLIENT_ID`
- `AZ_DEPLOY_CLIENT_SECRET`

注意：`AZ_LOCATION` 是当前项目默认的 Azure 资源区域，但不一定等于 Purview 最终可选区域。

如果你希望初始化后同时把某个用户或组设为 Purview Root Collection Admin，建议你事先准备该用户或组的 Microsoft Entra Object ID。

## 初始化目标

完成后，你应当达到以下结果：

1. Azure 订阅已注册 Purview 所需 Resource Provider。
2. Azure 中存在一个可用的 Microsoft Purview account。
3. Purview account 已可在 `https://purview.microsoft.com/` 中打开。
4. 至少有一个 Root Collection Admin 已被配置。

## 前置条件

请先确认以下条件：

1. 你用于操作的账号在当前 Subscription 上至少具有 `Contributor` 权限，推荐 `Owner`。
2. 该账号或对应管理员可在 Microsoft Entra 中读取用户、组或服务主体信息。
3. 本地已安装 Azure CLI。
4. 本地网络可以访问 Azure Portal、Microsoft Entra 和 `purview.microsoft.com`。

## 步骤 1：确认当前订阅与租户信息

先打开 `.env.local`，确认以下值是否正确：

- `AZ_SUBSCRIPTION_ID=47da4b42-0493-49ff-b3c8-45df3ae06821`
- `AZ_RESOURCE_GROUP=AIGovernDemoRG`
- `AZ_LOCATION=canadaeast`
- `AZ_DEPLOY_TENANT_ID=7d3389c6-5b33-43be-b0fd-d7c303755fb5`

如果后续你想使用脚本自动初始化，也会复用这些值。

## 步骤 2：登录 Azure Portal

1. 打开 `https://portal.azure.com/`
2. 使用有权限的账号登录。
3. 切换到目标 Subscription：`47da4b42-0493-49ff-b3c8-45df3ae06821`
4. 确认目标 Resource Group 是 `AIGovernDemoRG`

预期结果：你能在 Azure Portal 中看到目标 Subscription 和 Resource Group。

## 步骤 3：注册 Purview 相关 Resource Provider

在 Azure Portal 中，进入 Subscription 后，找到 `Resource providers`，依次确认以下 Provider 已注册：

1. `Microsoft.Purview`
2. `Microsoft.Storage`
3. `Microsoft.EventHub`

如果状态不是 `Registered`，请手动点击 `Register`。

预期结果：以上三个 Provider 均为 `Registered`。

## 步骤 4：决定 Purview account 名称

当前 `.env.local` 没有专门定义 Purview account 名称，因此需要你手动决定一个全局唯一名称。

建议命名规则：

- 全部小写
- 只使用字母和数字
- 尽量短
- 带上项目缩写

示例：

- `aigovernpurview01`
- `aigovpurviewce01`
- `commercialpurview01`

注意：Purview account 名称在 Azure 中要求全局唯一。如果名称冲突，需要更换后重试。

## 步骤 5：创建 Microsoft Purview account

### 先判断你看到的是不是“Free 升级到 Enterprise”的正常提示

如果你在 Azure Portal 创建 Purview account 的最后一步看到类似提示：

`Looks like you already have a Microsoft Purview (Free) account. Creating a new account will upgrade this into the Enterprise version.`

同时你又能直接登录 `https://purview.microsoft.com/`，这通常表示：

1. 你的 tenant 已经拥有一个租户级的 Microsoft Purview Free 实例。
2. 这个 Free 实例是组织级入口，不一定先对应一个可见的 Azure `Microsoft.Purview/accounts` 资源。
3. 你当前在 Azure Portal 里执行的“创建 Purview account”，本质上不是在额外创建第二个独立环境，而是在把这个 Free 实例升级为 Enterprise，并创建它对应的 Azure linked resource。

也就是说，这个提示本身通常是正常的，并不等价于“你已经有一个 Azure Purview account 资源”。

建议你在继续点击最终创建前，先到 Purview 门户里确认：

1. 打开 `https://purview.microsoft.com/`
2. 进入 `Settings`
3. 选择 `View all settings`
4. 查看 `Account type`

如果这里显示是 `Free`，那就说明当前情况就是“tenant 已有 Free，Azure Portal 正在准备把它升级到 Enterprise”。

如果这里显示是 `Enterprise`，那就不要继续创建，需要先检查当前订阅或当前 tenant 中是否已经存在已升级的主账号。

### 关于 Region 只能选择一个固定值

如果你在创建 Enterprise 时发现区域并不能自由选择，或者最终只能选择例如 `West US3`，这通常也是正常的。

原因是：

1. 你的 tenant 已先拥有 Purview Free。
2. 从 Free 升级到 Enterprise 时，Enterprise 区域会沿用微软为该租户映射或锁定的区域。
3. 这个区域不一定和你的 Azure 资源主区域一致，也不一定等于 `.env.local` 里的 `AZ_LOCATION`。

这不代表你的 Azure SQL、Blob、M365 以后必须都部署在 `West US3`。Purview 主账号区域和被治理数据源区域可以不同。

如果门户最终只允许 `West US3`，并且创建成功，就以实际创建结果为准。

1. 在 Azure Portal 搜索 `Microsoft Purview accounts`
2. 点击 `Create`
3. 填写以下信息：
   - Subscription：`47da4b42-0493-49ff-b3c8-45df3ae06821`
   - Resource group：`AIGovernDemoRG`
   - Account name：使用上一步确定的名称
   - Region：以门户允许的最终区域为准。如果被限制，只能选择该固定区域。
4. `Networking` 页面：
   - 初始化阶段建议选择允许公共访问，降低首次创建复杂度
   - 不先启用 private endpoint
5. `Tags` 页面建议添加：
   - `Purview environment=Proof of Concept`
   - `Project=AIGovernDataPrivacy`
6. 点击 `Review + Create`
7. 点击 `Create`

预期结果：Azure 中成功创建一个新的 Microsoft Purview account。

## 步骤 6：打开 Purview 门户

1. 创建完成后，进入刚创建的 Purview account 资源页。
2. 点击 `Open Microsoft Purview portal`，或者直接访问 `https://purview.microsoft.com/`
3. 首次进入时接受条款和初始设置。

预期结果：你可以在 Purview 门户中看到该账号，并正常进入主页。

## 步骤 7：设置 Root Collection Admin

Purview 初始化后，建议至少配置一个 Root Collection Admin。

可选做法有两种：

### 做法 A：把你的人工管理员用户设为 Root Collection Admin

1. 在 Microsoft Entra ID 中找到你的管理员用户。
2. 复制该用户的 `Object ID`。
3. 在 Azure CLI 或后续脚本中，将该 Object ID 添加为 Root Collection Admin。

这是推荐做法，因为后续你需要通过门户继续做手动配置。

### 做法 B：先把部署 SPN 设为 Root Collection Admin

如果你当前只是想先完成环境初始化，也可以先把 `.env.local` 中的部署 SPN 对应 Service Principal 设为 Root Collection Admin，后续再补加人工管理员用户。

这个做法的优点是可完全自动化，缺点是后续门户人工操作不如直接给用户分配角色方便。

## 步骤 8：校验初始化结果

请检查以下内容：

1. Azure Portal 中存在 Purview account 资源。
2. Purview 门户可以正常打开。
3. Root Collection Admin 已成功添加至少一个对象。
4. 资源所在区域、资源组、订阅符合预期。

## 推荐的后续动作

Purview 基础环境初始化完成后，建议下一步按以下顺序推进：

1. 先确认门户访问与角色分配是否正常。
2. 先做 M365 侧的最小初始化，例如敏感度标签骨架。
3. 再进入 Azure 数据治理侧，逐步接入数据源。
4. 如果当前应用仍然使用单一应用身份访问 Azure SQL，可继续参考同目录设计文档 `Purview 标签驱动的应用层数据授权设计.md`，用 Purview 标签 + Entra 组 + 应用层裁决实现 A/B 差异化可见性。

## 一键脚本说明

本目录中的脚本 `一键初始化purview 环境.sh` 用于自动完成以下动作：

1. 自动加载 `.env.local`
2. 使用部署 SPN 登录 Azure
3. 设置目标 Subscription
4. 注册 `Microsoft.Purview`、`Microsoft.Storage`、`Microsoft.EventHub`
5. 自动推导或使用指定的 Purview account 名称
6. 如账号不存在则创建 Purview account
7. 尝试为 Root Collection 添加管理员

脚本默认行为说明：

1. 如果没有提供 `PURVIEW_ACCOUNT_NAME`，脚本会自动根据现有变量生成一个名称。
2. 如果没有提供 `PURVIEW_ROOT_COLLECTION_ADMIN_OBJECT_ID`，脚本会默认把部署 SPN 的 Service Principal Object ID 加为 Root Collection Admin。
3. 脚本尽量按幂等方式执行，已存在的资源不会重复创建。

在仓库根目录下，推荐这样执行：

```bash
bash "doc/一键初始化purview 环境.sh"
```

## 建议追加到 `.env.local` 的可选变量

为了让脚本输出更可控，建议后续在 `.env.local` 追加以下可选变量：

```dotenv
PURVIEW_ACCOUNT_NAME=
PURVIEW_LOCATION=
PURVIEW_MANAGED_RESOURCE_GROUP=
PURVIEW_PUBLIC_NETWORK_ACCESS=Enabled
PURVIEW_ROOT_COLLECTION_ADMIN_OBJECT_ID=
```

说明：

1. `PURVIEW_ACCOUNT_NAME`：显式指定 Purview account 名称。
2. `PURVIEW_LOCATION`：显式指定 Purview 使用的区域。若已创建成功，建议填实际值，例如 `westus3`。
3. `PURVIEW_MANAGED_RESOURCE_GROUP`：显式指定 Purview 托管资源组名称。
4. `PURVIEW_PUBLIC_NETWORK_ACCESS`：初始化阶段建议为 `Enabled`。
5. `PURVIEW_ROOT_COLLECTION_ADMIN_OBJECT_ID`：建议填人工管理员用户或管理员组的 Object ID。

## 风险与说明

1. Purview account 名称全局唯一，自动生成名称也可能碰撞。
2. 初始化脚本依赖 Azure CLI `purview` 扩展，该扩展当前为 preview。
3. Root Collection Admin 的最佳实践是使用管理员用户或管理员组，而不是长期只依赖部署 SPN。
4. 如果租户先有 Free，再升级到 Enterprise，Purview 区域可能由平台决定，而不是由 `AZ_LOCATION` 决定。
5. 本文档和脚本只负责基础环境初始化，不对后续 M365 或数据源治理配置做任何自动化操作。
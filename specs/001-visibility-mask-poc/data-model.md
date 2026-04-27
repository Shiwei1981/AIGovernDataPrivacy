# 数据模型：AIGovernDataPrivacy POC 双界面数据可见性与掩码治理

## 1. 范围说明

本数据模型以用户确认的六张数据库基线表为核心，同时补充网站会话、外部 API 契约对象、策略更新命令等逻辑模型。所有 SQL 字段名在最终进入代码前，仍必须再次通过 live DB metadata 复核。

## 2. 核心数据库实体

### 2.1 Classification

| 字段 | 类型 | 约束/规则 | 说明 |
|------|------|-----------|------|
| `ID` | 待 live metadata 复核 | 主键 | 分类主键 |
| `classification` | 待 live metadata 复核 | 唯一性待复核；用于文本匹配 | Purview 分类匹配值 |

### 2.2 EntraGroupName

| 字段 | 类型 | 约束/规则 | 说明 |
|------|------|-----------|------|
| `ID` | 待 live metadata 复核 | 主键 | Entra 组主键 |
| `entra_group_name` | 待 live metadata 复核 | 文本匹配源；规整前原值保留 | 可参与策略匹配的组名 |

### 2.3 VisibilityCode

| 字段 | 类型 | 约束/规则 | 说明 |
|------|------|-----------|------|
| `ID` | 待 live metadata 复核 | 主键；也承担排序优先级 | 可见性值主键 |
| `visibility-code` | 待 live metadata 复核 | 网站 dropdown 3 展示值 | 最终返回/展示的可见性文本 |

### 2.4 VisibilityPolicy

| 字段 | 类型 | 约束/规则 | 说明 |
|------|------|-----------|------|
| `ID` | 待 live metadata 复核 | 主键 | 策略记录主键 |
| `classification-ID` | 待 live metadata 复核 | FK -> `Classification.ID` | 分类引用 |
| `entra-group-ID` | 待 live metadata 复核 | FK -> `EntraGroupName.ID` | Entra 组引用 |
| `visibility-code-ID` | 待 live metadata 复核 | FK -> `VisibilityCode.ID` | 可见性引用 |

**验证规则**

- `classification-ID` + `entra-group-ID` 在网站更新时必须命中且仅命中一条策略；
- `QueryVisibility` 可基于同一分类匹配多个 group 候选策略，取最小 `visibility-code-ID`。

### 2.5 VisibilityQueryLog

| 字段 | 类型 | 约束/规则 | 说明 |
|------|------|-----------|------|
| `ID` | 待 live metadata 复核 | 主键 | 查询日志主键 |
| `qualifiedname` | 待 live metadata 复核 | 必填 | 输入 `QualifiedName` |
| `entra-group-name` | 待 live metadata 复核 | 必填；逗号拼接规整后组名 | 用于匹配的组名集合 |
| `visibility-code` | 待 live metadata 复核 | 必填 | 返回的最终可见性值 |
| `log-datetime` | 待 live metadata 复核 | 必填；由应用写 UTC | 审计时间 |

### 2.6 MaskLog

| 字段 | 类型 | 约束/规则 | 说明 |
|------|------|-----------|------|
| `ID` | 待 live metadata 复核 | 主键 | 掩码日志主键 |
| `qualifiedname` | 待 live metadata 复核 | 必填 | 输入 `QualifiedName` |
| `mask-method` | 待 live metadata 复核 | 固定写 `*` | 掩码方法 |
| `mask-output` | 待 live metadata 复核 | 必填 | 实际输出结果 |
| `log-datetime` | 待 live metadata 复核 | 必填；由应用写 UTC | 审计时间 |

## 3. 逻辑实体

### 3.1 QueryVisibilityRequest

| 字段 | 类型 | 校验 |
|------|------|------|
| `QualifiedName` | string | 必填，非空 |
| `UserPrincipalName` | string | 必填，非空，需满足 UPN 基本格式 |

### 3.2 QueryVisibilitySuccessResponse

| 字段 | 类型 | 校验 |
|------|------|------|
| `visibility` | string | 必填，来自 `visibility-code` |

### 3.3 QueryVisibilityFailureResponse

| 字段 | 类型 | 校验 |
|------|------|------|
| `failureCode` | string | 必填 |
| `failureMessage` | string | 必填 |

### 3.4 MaskRequest

| 字段 | 类型 | 校验 |
|------|------|------|
| `MaskInput` | string | 必填；允许空字符串 |
| `QualifiedName` | string | 必填，非空 |

### 3.5 MaskSuccessResponse

| 字段 | 类型 | 校验 |
|------|------|------|
| `MaskOutput` | string | 长度必须等于 `MaskInput` |

### 3.6 WebsiteSession

| 字段 | 类型 | 校验/说明 |
|------|------|-----------|
| `user_principal_name` | string | 登录后必填 |
| `display_name` | string | 可选 |
| `groups` | string[] | 可选，仅用于网站显示或审计时的最小必要信息 |
| `expires_at` | datetime | 必填，用于 cookie/session 生命周期控制 |
| `auth_source` | enum(`entra`,`mock`) | 必填；`mock` 仅测试环境允许 |

### 3.7 WebsiteBootstrapPayload

| 字段 | 类型 | 说明 |
|------|------|------|
| `classifications` | `Classification[]` | dropdown 1 数据源 |
| `entraGroupNames` | `EntraGroupName[]` | dropdown 2 数据源 |
| `visibilityCodes` | `VisibilityCode[]` | dropdown 3 数据源 |
| `policyRows` | `VisibilityPolicyView[]` | 联合策略表 |
| `currentUser` | `WebsiteSession` 简化视图 | 当前登录用户 |

### 3.8 VisibilityPolicyView

| 字段 | 类型 | 说明 |
|------|------|------|
| `classification` | string | 展示值 |
| `entraGroupName` | string | 展示值 |
| `visibilityCode` | string | 展示值 |

### 3.9 PolicySelectionQuery

| 字段 | 类型 | 校验 |
|------|------|------|
| `classification` | string | 必填 |
| `entraGroupName` | string | 必填 |

### 3.10 PolicyUpdateCommand

| 字段 | 类型 | 校验 |
|------|------|------|
| `classification` | string | 必填，必须可解析到唯一 `Classification.ID` |
| `entraGroupName` | string | 必填，必须可解析到唯一 `EntraGroupName.ID` |
| `visibilityCode` | string | 必填，必须可解析到唯一 `VisibilityCode.ID` |

## 4. 关系模型

```text
Classification 1 --- * VisibilityPolicy * --- 1 EntraGroupName
VisibilityCode 1 --- * VisibilityPolicy

QueryVisibilityRequest
  -> Purview classification
  -> Entra group names
  -> VisibilityPolicy candidates
  -> VisibilityCode
  -> VisibilityQueryLog

MaskRequest
  -> MaskOutput
  -> MaskLog
```

## 5. 状态转换

### 5.1 网站登录状态

```text
Anonymous
  -> (OIDC login success) AuthenticatedSession
  -> (OIDC login failure) AuthenticationFailed

AuthenticatedSession
  -> (logout) Anonymous
  -> (session expiry / invalid cookie) AuthenticationFailed
```

### 5.2 QueryVisibility 执行状态

```text
Received
  -> PurviewResolved
  -> Failed(PURVIEW_LOOKUP_FAILED / CLASSIFICATION_NOT_FOUND)

PurviewResolved
  -> GroupsResolved
  -> Failed(ENTRA_GROUP_LOOKUP_FAILED)

GroupsResolved
  -> PolicyResolved
  -> Failed(VISIBILITY_POLICY_NOT_FOUND / VISIBILITY_POLICY_NOT_UNIQUE)

PolicyResolved
  -> Logged
  -> Failed(VISIBILITY_LOG_WRITE_FAILED)

Logged
  -> RespondedSuccess
```

### 5.3 Mask 执行状态

```text
Received
  -> Masked
  -> Failed(MASK_FAILED)

Masked
  -> Logged
  -> Failed(MASK_LOG_WRITE_FAILED)

Logged
  -> RespondedSuccess
```

### 5.4 网站策略更新状态

```text
SelectionProvided
  -> CurrentPolicyLoaded
  -> Failed(POLICY_CURRENT_VALUE_NOT_FOUND / POLICY_CURRENT_VALUE_INVALID)

CurrentPolicyLoaded
  -> UpdateSubmitted

UpdateSubmitted
  -> Updated
  -> Failed(POLICY_TARGET_NOT_UNIQUE / POLICY_TARGET_NOT_FOUND / VISIBILITY_CODE_NOT_FOUND)

Updated
  -> BootstrapReloaded
```

## 6. 关键验证点

- 所有带连字符字段名在 SQL 中必须经 live metadata 复核后正确 quoting；
- `MaskInput=""` 时，`MaskOutput` 允许为空字符串，但仍应按成功路径记录日志；
- 网站更新策略时不得直接信任前端传入 ID，必须由文本解析出 ID；
- 网站 own backend APIs 与 external APIs 的服务对象必须逻辑分层，避免 runtime 互相调用。

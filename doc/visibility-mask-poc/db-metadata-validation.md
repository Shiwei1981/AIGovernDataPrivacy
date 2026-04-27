# 数据库元数据复核记录

## 目标表

- `dbo.classification`
- `dbo.entra_group_name`
- `dbo.visibility_code`
- `dbo.visibility_policy`
- `dbo.visibility_query_log`
- `dbo.mask_log`

## 已知基线

当前实现按需求文档中的以下字段基线编码，并对带连字符字段统一采用显式 quoting：

- `ID`
- `classification`
- `entra_group_name`
- `visibility-code`
- `classification-ID`
- `entra-group-ID`
- `visibility-code-ID`
- `qualifiedname`
- `entra-group-name`
- `mask-method`
- `mask-output`
- `log-datetime`

## 本次实施中的复核结论

- 实施前：缺少可确认可用的实时数据库连接上下文，无法直接在当前文档阶段确认 live metadata。
- 实施后：已按任务要求再次尝试 live metadata 复核；实际结果以本文件后续“二次复核结果”小节为准。

## 二次复核结果

### 执行时间

- 2026-04-25（本次实现收尾阶段）

### 执行方式

- 使用仓库内 `.env.local.PurviewIntegrated` 的现有变量名加载运行时配置；
- 通过应用实现中的 `SqlConnectionFactory` 直接尝试建立 Azure SQL 连接；
- 执行 `INFORMATION_SCHEMA.COLUMNS` 查询，目标表为：
  - `classification`
  - `entra_group_name`
  - `visibility_code`
  - `visibility_policy`
  - `visibility_query_log`
  - `mask_log`

### 实际结果

- **结果：复核成功，已取得 live metadata 结果集。**
- **认证方式：** 使用同一应用身份对应的 Entra access token 访问 Azure SQL Database。
- **查询来源：** `INFORMATION_SCHEMA.COLUMNS`

### 实时列清单

| 表名 | 列名 | 类型 | 可空 |
|------|------|------|------|
| `classification` | `ID` | `int` | `NO` |
| `classification` | `classification` | `nvarchar` | `NO` |
| `entra_group_name` | `ID` | `int` | `NO` |
| `entra_group_name` | `entra_group_name` | `nvarchar` | `NO` |
| `visibility_code` | `ID` | `int` | `NO` |
| `visibility_code` | `visibility-code` | `nvarchar` | `NO` |
| `visibility_policy` | `ID` | `int` | `NO` |
| `visibility_policy` | `classification-ID` | `int` | `NO` |
| `visibility_policy` | `entra-group-ID` | `int` | `NO` |
| `visibility_policy` | `visibility-code-ID` | `int` | `NO` |
| `visibility_query_log` | `ID` | `int` | `NO` |
| `visibility_query_log` | `qualifiedname` | `nvarchar` | `YES` |
| `visibility_query_log` | `entra-group-name` | `nvarchar` | `YES` |
| `visibility_query_log` | `visibility-code` | `nvarchar` | `YES` |
| `visibility_query_log` | `log-datetime` | `datetime` | `NO` |
| `mask_log` | `ID` | `int` | `NO` |
| `mask_log` | `qualifiedname` | `nvarchar` | `YES` |
| `mask_log` | `mask-method` | `nvarchar` | `NO` |
| `mask_log` | `mask-output` | `nvarchar` | `YES` |
| `mask_log` | `log-datetime` | `datetime` | `NO` |

### 结论

1. 六张目标表与需求中的字段命名一致；
2. 所有带连字符字段均确认为真实列名，代码中的显式 quoting 方案成立；
3. `visibility_query_log` 与 `mask_log` 中的 `qualifiedname` / `visibility-code` / `entra-group-name` / `mask-output` 允许为空，`log-datetime` 为非空；
4. 当前 repository 中的 schema constants 与 SQL 标识符使用已和 live metadata 对账完成；
5. 因此：
   - `T006`：完成；
   - `T047`：完成；
   - `T053`：完成。

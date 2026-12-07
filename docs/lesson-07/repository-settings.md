# 仓库合并保护

## main 保护

在 Settings → Rules → Rulesets 或分支保护设置中，对 `main` 启用：

- 合并必须通过 Pull Request，至少一名非作者批准。
- 新提交使旧批准失效，未解决的评审讨论阻止合并。
- 禁止强制推送和删除主干。
- CI 首次在平台通过后，将工作流 `Quality and images` 的 `quality-and-images` 作业设为必需项，检查来源选 GitHub Actions。

## 生效验证

使用临时文档变更检查 PR 的评审要求，核对规则为 Active 且匹配 `main`，确认强推和删除受到保护，并用隔离分支失败的 PR 验证必需检查阻止合并。记录目标分支、规则名称、检查结果；仅保存操作指南不能视为配置已生效。

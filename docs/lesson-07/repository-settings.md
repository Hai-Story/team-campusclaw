# 仓库合并保护

## main 保护

在 Settings → Rules → Rulesets 或分支保护设置中，对 `main` 启用：

- 合并必须通过 Pull Request，至少一名非作者批准。
- 新提交使旧批准失效，未解决的评审讨论阻止合并。
- 禁止强制推送和删除主干。
- CI 首次在平台通过后，将工作流 `Quality and images` 的 `quality-and-images` 作业设为必需项，检查来源选 GitHub Actions。

## 生效验证

使用临时文档变更检查 PR 的评审要求，核对规则为 Active 且匹配 `main`，确认强推和删除受到保护，并用隔离分支失败的 PR 验证必需检查阻止合并。记录目标分支、规则名称、检查结果；仅保存操作指南不能视为配置已生效。

### 2026-12-08 实测结果

- **受测目标**：`Hai-Story/team-campusclaw` 的 `main` 分支（基线提交 `511b23b2a1f916bed9f9410c5a5a6956796c6d29`），启用经典分支保护规则（Branch Protection）。
- **保护配置核实（GitHub API 脱敏摘要）**：
  - `GET /repos/Hai-Story/team-campusclaw/branches/main` 返回 `protected=true`。
  - `GET /repos/Hai-Story/team-campusclaw/branches/main/protection` 返回：
    - Pull Request 审批：`required_approving_review_count=1`（须至少一名非作者批准）、`dismiss_stale_reviews=true`、`require_code_owner_reviews=false`、`required_conversation_resolution=true`。
    - 必需状态检查：`quality-and-images`（来源 GitHub Actions，`app_id=15368`，`strict=false`）。
    - 管理员与分支防破坏：`enforce_admins=true`、`allow_force_pushes=false`、`allow_deletions=false`。
- **红灯 PR 阻断演练**：
  - 基于 `origin/main`（`511b23b`）新建临时分支 `verify/red-pr-block-proof`，仅将 `frontend/tests/grading.test.mjs` 第 30 行受控断言的预期值由 `false` 改为 `true`（提交 `d913312`），向 `main` 提交临时 [PR #6](https://github.com/Hai-Story/team-campusclaw/pull/6)。
  - 工作流 `Quality and images`（`pull_request` 事件，[Run #12 · 48035785973](https://github.com/Hai-Story/team-campusclaw/actions/runs/48035785973)，UTC `2026-12-08 10:03:51`–`10:06:43`）在 `Run make check` 步骤因 `frontend/tests/grading.test.mjs:30:8` 断言失败（`ERR_ASSERTION: false !== true`）退出 2，结论为 `failure`；同提交 `push` 事件（[Run #11 · 48035775214](https://github.com/Hai-Story/team-campusclaw/actions/runs/48035775214)）同样为 `failure`。
  - 在 PR 处于 Open 且无合并冲突（`mergeable=true`）状态下，GitHub REST API 返回 `mergeable_state="blocked"`，`gh pr view` 返回 `mergeStateStatus="BLOCKED"`、`reviewDecision="REVIEW_REQUIRED"`，必需检查 `quality-and-images` 为 `FAILURE`，证实主干保护已阻断红灯 PR 合入。
  - 实证采集完成后，已于 UTC `2026-12-08 10:11:51` 关闭 [PR #6](https://github.com/Hai-Story/team-campusclaw/pull/6)（`mergedAt=null`，未合并）并删除远端分支 `verify/red-pr-block-proof`。

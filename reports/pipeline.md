# 自动构建与版本追溯

工作流 `.github/workflows/quality.yml` 在推送、PR 和合并队列上运行。检出触发提交的完整历史后，创建隔离替身环境，依次执行 `make check`、`make check-security` 和 `make image`。任一命令失败就停止制品步骤。通过的制品用同一次运行的完整 SHA 标记，并校验四个镜像的 OCI revision 后保存镜像及 SHA-256 校验和。

本地从空目录启动与镜像标识的验证见[启动复现](boot-reproduce.md)，功能和安全门禁输出见[红绿记录](gate-red-green.md)。

## 本机构建复核

日期：2026-11-23。隔离环境的两条本地门禁退出 0 后，执行 `make image` 退出 0。镜像版本与 OCI revision 四项一致。

| 制品 | 实际镜像 ID | OCI revision |
| --- | --- | --- |
| api | `sha256:697a52f2f105a2e3e20112fe037ac18b126dc2ae504b275240a200b818349bd7` | `local-7273fe272f35` |
| web | `sha256:9aee0f9413babfe6fe3bfa0da42a8e61a5a723b02f08cb1c101c931f2b00db35` | `local-7273fe272f35` |
| mcp | `sha256:b994cd0df4f09e3a04e2e8b048800e3ad9f179cd8eaace18d99feffe6f9e6933` | `local-7273fe272f35` |
| observe | `sha256:5a7432e089f0b869c98da4cf260f3bc3ceadd6f685fd40f381dac7b8ac153685` | `local-7273fe272f35` |

本地 `docker save ... | gzip` 结果的 SHA-256 为 `f00cd94eb881199cb51e5b87b3d15ce7a5802d5ec16ba951b462042125d0cb8e`。以上证据来自 macOS 的容器运行环境。

## 合并基线复验

2026-11-23，基线 `dfbe5a787114`，受测源码树 `bff5176320156254d2ddac9c9763e631d0c344a8`。独立检出和空数据卷的 Compose 启动通过；`make check` 通过 25 组 API 用例，`make check-security` 与 `make image` 均退出 0。工作流通过 actionlint 检查。首次镜像构建遇到 npm 下载连接重置，使用原配置重试后完成构建。

四个镜像均带 `local-bff517632015` 的 OCI revision。压缩制品以 SHA-256 `3d82d0f526f9245a82c080add376a2f09230e8e90b29aee4cd9961c5e0b3282c` 校验，经 Docker 导入后逐个复核标签与 revision。此项为本地制品往返验证。

## 平台复核

下列 `Quality and images` 记录由 GitHub Actions API 核对。#1–#4 是第 10 课协作分支推送，#5 是 PR #4，#6 是合并后的主干推送；#7–#8 是第 11 课协作分支推送，#9 是 PR #5，#10 是 PR #5 合并后的主干推送；#11–#12 是红灯 PR #6 的阻断演练。#13–#20 是 PR #7 和 PR #8 的分支推送、PR 检查与合并后的主干推送。时间使用 UTC。

| 运行 | 启动时间（UTC） | 事件 HEAD | 结果 |
| --- | --- | --- | --- |
| [#1 · 46889275587](https://github.com/Hai-Story/team-campusclaw/actions/runs/46889275587) | 2026-12-02 13:13:55 | `7db2140` | failure。OpenAPI 一致性检查报过期，`make check` 退出 2。安全门禁和制品步骤均跳过 |
| [#2 · 46895683391](https://github.com/Hai-Story/team-campusclaw/actions/runs/46895683391) | 2026-12-02 13:49:43 | `51d0702` | success。修复 OpenAPI 生成顺序后，两道门禁和镜像验证通过，制品已上传 |
| [#3 · 46906155018](https://github.com/Hai-Story/team-campusclaw/actions/runs/46906155018) | 2026-12-02 14:44:37 | `8da20e8` | success。两道门禁和镜像验证通过，制品已上传 |
| [#4 · 47850768891](https://github.com/Hai-Story/team-campusclaw/actions/runs/47850768891) | 2026-12-07 15:10:29 | `269b7ba` | success。功能、安全和镜像步骤通过，制品已上传 |
| [#5 · 47850915194](https://github.com/Hai-Story/team-campusclaw/actions/runs/47850915194) | 2026-12-07 15:11:10 | `269b7ba` | success。PR #4 两道门禁和镜像验证通过，制品已上传 |
| [#6 · 47852881533 · attempt 1](https://github.com/Hai-Story/team-campusclaw/actions/runs/47852881533/attempts/1) | 2026-12-07 15:20:37 | `f98b16c` | failure。`apitest/cases/api/learning-diagnosis/explanation/POST.py` 第 23 行断言失败，`make check` 退出 2，安全与制品步骤跳过 |
| [#6 · 47852881533 · attempt 2](https://github.com/Hai-Story/team-campusclaw/actions/runs/47852881533/attempts/2) | 2026-12-07 15:32:50 | `f98b16c` | success。原用例通过，安全与镜像校验通过，制品已上传 |
| [#7 · 48002989831](https://github.com/Hai-Story/team-campusclaw/actions/runs/48002989831) | 2026-12-08 06:31:55 | `869ef0b` | success。两道门禁和镜像验证通过，制品已上传 |
| [#8 · 48020634812](https://github.com/Hai-Story/team-campusclaw/actions/runs/48020634812) | 2026-12-08 08:33:00 | `0731b76` | success。覆盖率、查询计划、风险与报告门禁及镜像验证通过，制品已上传 |
| [#9 · 48023766481](https://github.com/Hai-Story/team-campusclaw/actions/runs/48023766481) | 2026-12-08 08:52:41 | `0731b76` | success。PR #5 两道门禁和镜像验证通过，制品 `campusclaw-72582f587c3908a95ed2c4fbbe67f48964458fb5` 已上传 |
| [#10 · 48024817576](https://github.com/Hai-Story/team-campusclaw/actions/runs/48024817576) | 2026-12-08 08:59:26 | `511b23b` | success。PR #5 合并后的 `main` 推送，两道门禁和镜像验证通过，制品 `campusclaw-511b23b2a1f916bed9f9410c5a5a6956796c6d29` 已上传 |
| [#11 · 48035775214](https://github.com/Hai-Story/team-campusclaw/actions/runs/48035775214) | 2026-12-08 10:03:47 | `d913312` | failure。临时演练分支 `verify/red-pr-block-proof` 推送，`frontend/tests/grading.test.mjs` 受控断言失败，`make check` 退出 2，安全与制品步骤跳过 |
| [#12 · 48035785973](https://github.com/Hai-Story/team-campusclaw/actions/runs/48035785973) | 2026-12-08 10:03:51 | `d913312` | failure。临时 [PR #6](https://github.com/Hai-Story/team-campusclaw/pull/6) 阻断演练，`frontend/tests/grading.test.mjs` 第 30 行断言失败，`make check` 退出 2，PR 返回 `mergeable_state=blocked`，已关闭未合并并删除演练分支 |
| [#13 · 48038102714](https://github.com/Hai-Story/team-campusclaw/actions/runs/48038102714) | 2026-12-08 10:17:08 | `c597bb6` | success。PR #7 初版分支推送 |
| [#14 · 48038114829](https://github.com/Hai-Story/team-campusclaw/actions/runs/48038114829) | 2026-12-08 10:17:12 | `c597bb6` | success。PR #7 初版检查 |
| [#15 · 48041001699](https://github.com/Hai-Story/team-campusclaw/actions/runs/48041001699) | 2026-12-08 10:33:55 | `02a409e` | success。PR #7 更新后分支推送 |
| [#16 · 48041009125](https://github.com/Hai-Story/team-campusclaw/actions/runs/48041009125) | 2026-12-08 10:33:58 | `02a409e` | success。PR #7 更新后检查 |
| [#17 · 48042885084](https://github.com/Hai-Story/team-campusclaw/actions/runs/48042885084) | 2026-12-08 10:45:03 | `bf7abac` | success。PR #7 合并后的 `main` 推送 |
| [#18 · 48045367783](https://github.com/Hai-Story/team-campusclaw/actions/runs/48045367783) | 2026-12-08 11:00:13 | `2cb5866` | success。PR #8 分支推送 |
| [#19 · 48045393864](https://github.com/Hai-Story/team-campusclaw/actions/runs/48045393864) | 2026-12-08 11:00:21 | `2cb5866` | success。PR #8 检查 |
| [#20 · 48047182083](https://github.com/Hai-Story/team-campusclaw/actions/runs/48047182083) | 2026-12-08 11:10:52 | `e165de2` | success。PR #8 合并后的 `main` 推送 |

2026-12-08 已启用 `main` 分支保护：GitHub API 核实 `protected=true`、必需检查 `quality-and-images`（GitHub Actions）、必需非作者审批数 1、`dismiss_stale_reviews=true`、`enforce_admins=true`、`required_conversation_resolution=true`，且禁止强推与删除；临时红灯 [PR #6](https://github.com/Hai-Story/team-campusclaw/pull/6)（[Run #12](https://github.com/Hai-Story/team-campusclaw/actions/runs/48035785973)）在门禁失败后处于 `mergeable_state=blocked` 并被保护规则阻断，已关闭未合并并删除远端分支。[生效验证](../docs/lesson-07/repository-settings.md#生效验证)

两次合并均发生于 2026-12-08（UTC）。

- PR #7 于 10:44:32 获首条非作者批准，10:45:00 合入 `bf7abac`。第二位非作者于 11:08:32 追加批准。[PR #7](https://github.com/Hai-Story/team-campusclaw/pull/7) · [合并前批准](https://github.com/Hai-Story/team-campusclaw/pull/7#pullrequestreview-6238811659) · [合并后批准](https://github.com/Hai-Story/team-campusclaw/pull/7#pullrequestreview-6239192513)
- PR #8 于 11:10:40 获非作者批准，11:10:49 合入 `e165de2`。[PR #8](https://github.com/Hai-Story/team-campusclaw/pull/8) · [批准记录](https://github.com/Hai-Story/team-campusclaw/pull/8#pullrequestreview-6239229093)

下载成功运行的同名制品后，可用下列命令核对校验和与镜像版本。

```bash
sha256sum -c images.tar.gz.sha256
docker load -i images.tar.gz
docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' campusclaw-team-api:<提交SHA>
```

镜像标签和 OCI revision 应等于工作流的 `GITHUB_SHA`。PR #4 的 #5 制品以合并预览的 `63cbed3e56a3eadca9291626770c71cff8e9f961` 标记。正式部署按就绪、迁移及审批流程执行。

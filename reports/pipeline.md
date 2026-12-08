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

下列 `Quality and images` 记录由 GitHub Actions API 核对。#1–#4 是协作分支推送，#5 是 PR #4，#6 是合并后的主干推送。时间使用 UTC。

| 运行 | 启动时间（UTC） | 事件 HEAD | 结果 |
| --- | --- | --- | --- |
| [#1 · 46889275587](https://github.com/Hai-Story/team-campusclaw/actions/runs/46889275587) | 2026-12-02 13:13:55 | `7db2140` | failure。OpenAPI 一致性检查报过期，`make check` 退出 2。安全门禁和制品步骤均跳过 |
| [#2 · 46895683391](https://github.com/Hai-Story/team-campusclaw/actions/runs/46895683391) | 2026-12-02 13:49:43 | `51d0702` | success。修复 OpenAPI 生成顺序后，两道门禁和镜像验证通过，制品已上传 |
| [#3 · 46906155018](https://github.com/Hai-Story/team-campusclaw/actions/runs/46906155018) | 2026-12-02 14:44:37 | `8da20e8` | success。两道门禁和镜像验证通过，制品已上传 |
| [#4 · 47850768891](https://github.com/Hai-Story/team-campusclaw/actions/runs/47850768891) | 2026-12-07 15:10:29 | `269b7ba` | success。功能、安全和镜像步骤通过，制品已上传 |
| [#5 · 47850915194](https://github.com/Hai-Story/team-campusclaw/actions/runs/47850915194) | 2026-12-07 15:11:10 | `269b7ba` | success。PR #4 两道门禁和镜像验证通过，制品已上传 |
| [#6 · 47852881533 · attempt 1](https://github.com/Hai-Story/team-campusclaw/actions/runs/47852881533/attempts/1) | 2026-12-07 15:20:37 | `f98b16c` | failure。`apitest/cases/api/learning-diagnosis/explanation/POST.py` 第 23 行断言失败，`make check` 退出 2，安全与制品步骤跳过 |
| [#6 · 47852881533 · attempt 2](https://github.com/Hai-Story/team-campusclaw/actions/runs/47852881533/attempts/2) | 2026-12-07 15:32:50 | `f98b16c` | success。原用例通过，安全与镜像校验通过，制品已上传 |

2026-12-08 查询 `main` 的 API 返回 `protected=false`。必需检查阻断合并与主干保护生效仍待验证。[核对步骤](../docs/lesson-07/repository-settings.md)

下载成功运行的同名制品后，可用下列命令核对校验和与镜像版本。

```bash
sha256sum -c images.tar.gz.sha256
docker load -i images.tar.gz
docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' campusclaw-team-api:<提交SHA>
```

镜像标签和 OCI revision 应等于工作流的 `GITHUB_SHA`。PR #4 的 #5 制品以合并预览的 `63cbed3e56a3eadca9291626770c71cff8e9f961` 标记。正式部署按就绪、迁移及审批流程执行。

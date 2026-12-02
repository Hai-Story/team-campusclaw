# 自动构建与版本追溯

2026-12-02 交接说明。本文原有记录随「张海峰-第10课交接.zip」提供，保留其原日期、环境和结论。本次复测及待完成事项汇总见[交付验证矩阵](delivery-matrix.md)。历史记录以原记录者的证据为准。

工作流 `.github/workflows/quality.yml` 在推送、PR 和合并队列上运行。检出触发提交的完整历史后，创建隔离替身环境，依次执行 `make check`、`make check-security` 和 `make image`。任一命令失败就停止制品步骤。通过的制品用同一次运行的完整 SHA 标记，并校验四个镜像的 OCI revision 后保存镜像及 SHA-256 校验和。

本地从空目录启动与镜像标识的验证见[启动复现](boot-reproduce.md)，功能和安全门禁输出见[红绿记录](gate-red-green.md)。当前工作在本地进行，平台运行编号和主干保护生效证据待平台实际验证。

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

2026-11-23，以团队合并提交 `dfbe5a787114` 为基线，重放第 10 课补丁后的受测源码树为 `bff5176320156254d2ddac9c9763e631d0c344a8`。独立检出和空数据卷的 Compose 启动通过；`make check` 通过 25 组 API 用例，`make check-security` 与 `make image` 均退出 0。工作流通过 actionlint 检查。首次镜像构建遇到 npm 下载连接重置，使用原配置重试后完成构建。

四个镜像均带 `local-bff517632015` 的 OCI revision。压缩制品以 SHA-256 `3d82d0f526f9245a82c080add376a2f09230e8e90b29aee4cd9961c5e0b3282c` 校验，经 Docker 导入后逐个复核标签与 revision。此项为本地制品往返验证。

## 平台复核

合并前由仓库维护者核对[主干保护步骤](../docs/lesson-07/repository-settings.md)。取一次成功运行及一次隔离失败 PR，记录运行编号、触发提交、检查结论和合并状态。对成功运行下载同名制品，在解包后验证：

```bash
sha256sum -c images.tar.gz.sha256
docker load -i images.tar.gz
docker image inspect -f '{{index .Config.Labels "org.opencontainers.image.revision"}}' campusclaw-team-api:<提交SHA>
```

平台记录应显示提交号、制品标签和标签值相同。正式部署须另走就绪检查、兼容迁移和发布审批。

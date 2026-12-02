# 交付验证矩阵

2026-12-02 交接说明。本文原有记录随「张海峰-第10课交接.zip」提供，保留其原日期、环境和结论。本次复测及待完成事项汇总见本文末尾的接续验收记录。历史记录以原记录者的证据为准。

## 现有资产盘点

| 可执行入口 | 实际最近记录（本轮开工前） | 证据 |
| --- | --- | --- |
| `make check`、`make check-security` | 2026-11-16 | [门禁红绿](gate-red-green.md)、[资产](security-baseline.md) |
| `make precheck` | 2026-11-16 | [权限与日志自查](security-precheck.md) |
| `python3 apitest/run_all.py --case api/tasks/GET.py` | 2026-11-16 全量执行 | [异步](async-response.md)、[并发](risk-concurrency.md)、[事务](risk-transaction.md) |

| 教学扩展各单项评测与 `python3 apitest/run_all.py --case learning-flow` | 以各场景实测日期为准 | [教学扩展](learning-expansion.md) |

## 交付路径

| 场景 | 可重复用例及判据 |
| --- | --- |
| D1-S1 解题引导 | `apitest/cases/api/walkthroughs/POST.py`：替身返回答案时仅出现错误事件，回答与阶段均未被接受 |
| D1-S1 教师终评为准 | `apitest/cases/api/submissions/review/PUT.py`：先终评，再完成在途模型请求，正式成绩及有效错题按终评走 |
| D1-S1 错题讲解 | `apitest/cases/api/submissions/explanation/POST.py`：放入标准答案的替身输出被拒，安全讲解带真实出处 |
| D1-S1 本班知识库 | `apitest/cases/api/delivery/GET.py`、`make check-security` 中的 SEC-02：本班命中、他班通用检索为空、越权详情与不存在同形 404 |
| D1-S1 异步 | A2-S1/S2/S3、A3-S1/S2：`apitest/cases/api/tasks/GET.py`、`apitest/cases/api/submissions/POST.py`；校验受理、停启恢复、结果唯一、并发幂等和事务回滚 |
| D1-S1 安全 | S1–S4：`apitest/cases/api/audit-events/GET.py`、`apitest/cases/api/teaching-audit/POST.py`、`apitest/cases/security/injections.py`；资产入口 `make check-security` |
| D1-S2 | [门禁红绿](gate-red-green.md)；工作流 `.github/workflows/quality.yml` |
| D2-S1 | `backend/internal/runtimehttp/http_test.go`；[启动复现](boot-reproduce.md) |
| D3-S1/S2 | `apitest/observe_delivery.py`、`deploy/observe/test_collector.py`；[面板与告警](observe-alert.md) |
| D4-S1 | `apitest/bench_delivery.py`；[压测对比](bench.md) |
| D5-S1 | `apitest/cases/api/delivery/GET.py`；[启动与移动走查证据](boot-reproduce.md) |
| D5-S2 | [反馈及独立验证](feedback.md)，[平台记录](pipeline.md) |

既有扩展的分项证据保留在[教学扩展](learning-expansion.md)及各 change 的任务条目；真实模型、人审与设备验证按各自证据核对。

## 教学扩展回归入口

| 规约范围 | 对应目录或测试 |
| --- | --- |
| 知识点、备课 | `apitest/cases/api/knowledge-points/`、`apitest/cases/api/lesson-plans/` |
| 讲题模拟、知识图谱 | `apitest/cases/api/walkthroughs/`、`apitest/cases/api/knowledge-graph/` |
| 命题、题库与多题作业 | `apitest/cases/api/question-bank/`、`apitest/cases/api/published-papers/` |
| 错题讲解、诊断及教学工具 | `apitest/cases/api/submissions/explanation/`、`apitest/cases/api/learning-diagnosis/`、`apitest/cases/api/learning-tools/` |
| 间隔复习与跨模块成绩链路 | `apitest/cases/api/review-cards/`、`apitest/cases/api/learning-flow/` |
| 九科、作业提醒与构建缓存 | `apitest/cases/api/assignments/subjects/`、`apitest/cases/api/zz-junior-examples/`、`apitest/cases/api/homework-notifications/`、`apitest/cases/api/workspace-cache/` |
| 教师页面交互、浏览器布局与真实模型 | 对应 change 的验收条目及 [教学扩展](learning-expansion.md)；替身全量结果与实机/人工记录分别核对 |

## 2026-12-02 接续与实际验收

执行人为张海峰，GitHub Hai-Story。用户授权直接从当前协作分支接续。远端 02 为 `7db2140abdfe25f205ed82a9f1be378bc5268a9f`，之后已存在 OpenAPI 确定性修复 `51d07020cf57f67db6dda1150f8ab6bfe5546d31`，本轮以该修复为父提交继续。

原始 03/04/05 补丁 SHA-256 全部符合 manifest，并在 02 的独立参考检出中逐步通过 `git apply --check --index`、`git apply --index` 及目标树比较。协作分支保留既有修复，03 仅调整补丁中一行上下文以兼容排序遍历，实际源码树因继承修复而变化。05 另补充本轮实测及历史记录来源。

| 步骤 | 原始目标树 | 实际受测源码树或状态 |
| --- | --- | --- |
| 03 | `4d72bcdeccd0eed86ba8ec03b8724316fbe59571` | `d00a1118b8fe0d03eebcacb4f1d0e99da7b16cc3` |
| 04 | `6ab8703cbcb51c902e7340954da55366be205964` | `623dea9ab931d8e74e4ccefd05ec0934b3d5e2de` |
| 05 | `516e1866841272ff6209bca83adada6badc54af6` | 原始补丁重放通过，最终树见 05 提交正文 |

03 完整提交为 `c178f96083616d6da896053b2b0399bf9b8563a8`，04 完整提交为 `d8f7f24389acf91155d39c1fdd55bfcedf163d0b`。两者作者及提交者使用 `Hai-Story <Hai-Story@users.noreply.github.com>`，推送后通过 GitHub 回读确认归属。

| 验收项 | 本轮结果 | 证据 |
| --- | --- | --- |
| D3 三技能、指标边界、故障告警和恢复 | PASS | [观测复测](observe-alert.md) |
| D4 完整两轮压测、计划、迁移重跑和旧镜像兼容 | PASS | [压测复测](bench.md) |
| OpenAPI 确定性修复与内部路由兼容 | PASS，公共路由一致性检查退出 0 | scripts/generate_openapi.py |
| 05 文档差异和严格规约检查 | PASS，git diff --check 与严格规约检查均退出 0 | 本矩阵及提交正文 |
| 全量功能及安全门禁、浏览器与实体设备 | 本次未重跑，既有记录保留原日期和来源 | 原有相关报告 |
| 平台门禁、非作者独立复现、异机和三位真实用户反馈 | 待实际执行并补证 | [反馈](feedback.md)、[平台](pipeline.md) |

本次提交交付覆盖 03–05 的实现与对应 Verify。任务 2.3 继续待完成。

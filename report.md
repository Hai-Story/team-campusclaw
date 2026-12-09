# 项目报告 · CampusClaw · 第 10 组

- **项目**：CampusClaw —— 中小学教研智能体功能扩展
- **成员与分工**：曾钰杰（制定规约与核查规则——提交集中在 `openspec/changes/`、`harness/rules/`、`report.md` 与 `reports/review-05.md`）；郑靖炫（系统开发、容器流水线与异机复验——提交集中在 `backend/`、`frontend/`、`.github/workflows/quality.yml`、`scripts/generate_openapi.py`、`reports/boot-reproduce.md` 与 `reports/pipeline.md`）；张海峰（项目验收、门禁压测与主干保护——提交集中在 `apitest/`、`Makefile`、`deploy/observe/`、`docs/lesson-07/repository-settings.md`、`reports/bench.md`、`reports/gate-red-green.md` 与三份高风险记录）。
- **仓库地址**：[https://github.com/Hai-Story/team-campusclaw](https://github.com/Hai-Story/team-campusclaw)
- **演示视频下载地址**：[https://disk.pku.edu.cn/link/AA5E00F826FD824CB19B38B4D091D6ED18](https://disk.pku.edu.cn/link/AA5E00F826FD824CB19B38B4D091D6ED18)（北大网盘）
- **使用的 Harness**：Codex（加载 `AGENTS.md`、`harness/rules/` 与 `.agents/skills/`）与 Cursor（加载 `.cursor/rules/campusclaw-review.mdc`）
- **支撑记录目录**：[reports/](https://github.com/Hai-Story/team-campusclaw/tree/main/reports)（评审记录、高风险三查、红绿门禁、压测、观测、异机启动与流水线记录）
- **提交日期**：2026-12-09

## 1 一句话介绍

CampusClaw 面向中小学教师与学生，解决备课命题材料整理重复、大班作业批改与错题反馈滞后、跨班教学资料难以隔离的问题：系统提供本班资料检索、九学科备课命题与异步作业批改，AI 仅给出对错初判与学习提示，教师独立确认最终分数和对错，各班讲义、作答与审计记录互不可见。

## 2 AI 写了什么

本组全部业务代码与 19 项 OpenSpec 规约（`openspec/changes/`）均由 AI 按先规约后实现的流程生成。代码与规约之外的 AI 产出逐项列全如下：

| 产出类别 | 具体内容 | 仓库路径 |
| --- | --- | --- |
| 规则与技能文件 | 常驻安全与评审底线、领域规则、四处同源七类核查表与开发流程技能 | `AGENTS.md`、`harness/rules/`、`.cursor/rules/campusclaw-review.mdc`、`.agents/skills/` |
| 测试与守门用例 | 五包 Go 边界单测、12 项前端行为测试、26 组 API 回归（含分页索引计划守门）与安全反例 | `backend/internal/{chunking,config,observability,subjects,runtimehttp}/`、`frontend/tests/`、`apitest/cases/` |
| 评审记录 | 5 份分层审核记录，覆盖自审缺陷、历史红项复验、人工确认规则化与异机独立复测 | `reports/review-{01,02,03,04,05}.md` |
| 高风险三查 | 并发接管与重投、作答事务回滚与恢复、跨班与角色权限三项脚本编排与复现记录 | `apitest/check_risks.py`、`reports/risk-concurrency.md`、`reports/risk-transaction.md`、`reports/risk-authz.md` |
| 压测与运行观测 | 多并发三路径压测脚本及索引前后对照报告、本机运维面板（`19090`）与就绪告警验证 | `apitest/bench_delivery.py`、`reports/bench.md`、`deploy/observe/`、`reports/observe-alert.md` |
| 门禁与 CI 编排 | 回归、安全、五包语句覆盖率、隔离业务红灯反证及 GitHub Actions 镜像构建流水线 | `Makefile`、`.github/workflows/quality.yml`、`scripts/check_go_coverage.py`、`scripts/prove_gate_red.py` |
| 报告防漂移校验 | 离线核对报告与文档中的相对路径、锚点、Make 目标、OpenSpec 编号与四处核查表一致性 | `scripts/verify_report_evidence.py`、`scripts/test_verify_report_evidence.py` |
| 启动与交付文档 | 空目录隔离启动、配置与数据字典、交付验证矩阵及主干分支保护核验说明 | `README.md`、`docs/`、`reports/delivery-matrix.md`、`reports/boot-reproduce.md` |

**使用的 Harness**：工程编码与本地自测采用 Codex（从 `AGENTS.md`、`harness/rules/` 与 `.agents/skills/` 加载规则），编辑器端同步加载 `.cursor/rules/campusclaw-review.mdc`。

七类代码核查清单存放在 [harness/rules/08-review.md](https://github.com/Hai-Story/team-campusclaw/blob/main/harness/rules/08-review.md#%E4%BB%A3%E7%A0%81%E6%A0%B8%E6%9F%A5)，并逐字同步到 `AGENTS.md`、`.cursor/rules/campusclaw-review.mdc` 与本报告，由 `make check-report` 自动防漂移校验：

| 核查类 | 核查问题 | 检查手段与判据 |
| --- | --- | --- |
| 接口入口 | 参数类型与边界是否校验？是否验证资源归属？响应是否含多余敏感字段？ | 对照 OpenAPI 跑接口用例，核对非法参数 400、未登录 401、跨班同形 404、归属与副作用。越权、敏感字段或约定外写入即退回。 |
| 业务逻辑 | 是否逐条满足 Scenario？状态转移及失败出口是否完整？ | AI 逐条对照 Scenario 并运行行为用例，人审核教学意图。缺场景、状态错误或失败出口不可达即退回。 |
| 数据库操作 | 多处写入是否同事务？唯一性是否由约束保证？并发失败是否回滚？ | 审查 SQL 和约束，脚本重放迁移、并发和回滚。核对关联表与两条分页的 EXPLAIN 索引。出现孤儿行、重复行、回滚失败或目标计划全表扫描即退回。 |
| 公共函数 | 是否重复复制逻辑？异常是否被吞掉？能否复用已有实现？ | 单元用例查空值和边界，`make check-coverage` 核对五包语句下限。AI 自审复用与调用契约，重复实现或丢失错误语义即退回。 |
| 错误处理 | 非法输入、依赖故障、约束冲突是否有明确结果？是否泄露内部信息？ | 重放非法输入、依赖中断和约束冲突，核对状态、恢复及脱敏。无明确错误、不可恢复或泄漏内部信息即退回。 |
| 安全与隐私 | 是否防越权、输入注入和敏感信息泄漏？日志与展示是否脱敏？ | 运行 `make check-security` 的密钥扫描、依赖审计与反例，人审核权限。跨班与不存在同形 404，拒绝无写入，资产与依赖按原阈值判定。 |
| 性能 | 是否循环逐条查库？过滤条件是否有索引？列表是否分页？ | 核对分页、逐条查库和执行计划，同数据复测 P95、吞吐和错误率。普通列表按规约预算判定，超预算或无界扫描即退回。记录见 `reports/bench.md`。 |

## 3 审核记录

项目按「AI 自审 → 脚本门禁 → 人工确认」三层核查，5 份评审独立存放于 `reports/`。前 4 份均由 AI 自审或脚本门禁发现问题并驱动修复，第 5 份由人工确认业务语义与门禁边界，并立刻写入规则与常驻用例，同时留有异机非作者复测及 GitHub 非作者批准记录：

| # | 用什么手段查 | 查了什么 | 怎么判的 | 结果 |
| --- | --- | --- | --- | --- |
| 01 | AI 自审 + 脚本门禁 + 成员独立复测 | 异步批改跨班读取、学生调终评、旧版本终评冲突及依赖/日志审计 | 跨班与不存在同形 404、学生写终评 403、旧版本 409、安全红项清零 | 独立重放三项业务通过；早期依赖与 SEC-07 日志字段红项在安全审计变更中修复复扫转绿。[reports/review-01.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/review-01.md) |
| 02 | AI 自审 + 故障注入脚本 | 审计预留与批改任务尝试次数（`backend/internal/grading/runner.go`、`backend/internal/auditlog/query.go`） | 审计预留失败不消耗模型调用与重试次数，分页快照不因查询自写重叠 | 自审报出预留失败消耗尝试次数；改按 `run_token` 释放并固定快照上界后实测尝试为 0。[reports/review-02.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/review-02.md) |
| 03 | AI 复审 + 临时约束故障注入 | 审计库不可达时的 503 保护、业务数据一致性与消费者恢复 | 审计故障返回 503 且无业务副作用，审计恢复后原任务成功完成 | 发现移表故障被启动迁移抵消；改用临时 `CHECK` 约束反例复跑，完整回归通过。[reports/review-03.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/review-03.md) |
| 04 | AI 自审 + OpenAPI 差异脚本 + 压测复跑 | 公开契约与内部运维路由对照、镜像构建与高并发检索稳定性 | 内部路径不进公开 OpenAPI，四镜像构建通过，同档压测保留 P95 与错误率 | 修复内部指标路径误报漏文档；检索单次 503 在独立 54,356 次负载复测中未再复现。[reports/review-04.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/review-04.md) |
| 05 | 人工确认（语义与取舍）+ 异机非作者复测 | 即时错题与正式统计口径、单/多题兼容契约、覆盖率与查询计划边界 | 终评优先且 AI 不写数值分、单题兼容且多题复用逐题终评、五包独立下限与两条分页索引 | 确认结果固化到 `harness/rules/07-data.md`、`harness/rules/02-backend.md`、`harness/rules/04-testing.md` 与常驻用例；另一成员在独立机器（Apple M5、Docker 29.7.2）复跑三查与主路径全部通过，PR #7、#8、#9 均获非作者 Approve 合入。[reports/review-05.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/review-05.md) |

## 4 高风险三查

三条高风险检查全部由脚本驱动隔离栈中的真实 MySQL 与 RabbitMQ 执行，人工只在用例设计阶段确认判据，不靠逐段读代码代替验证，且均已在两台独立机器上复跑通过：

- **并发（脚本）**：对同一任务重放消费者停启、租约过期接管、重复投递与同版本并发终评，断言过期执行的写入被丢弃、重投只产生 1 份结果、并发终评返回 `200/409`。实测过期写被丢弃、重投结果数始终为 1、并发终评返回 `200/409`。记录：[reports/risk-concurrency.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/risk-concurrency.md)
- **事务（脚本）**：通过真实 MySQL 临时约束向作答受理和终评历史注入写失败，并暂停中继验证补投，断言返回 503 后三表无孤儿行、中继恢复后发件箱由 `pending` 变为 `published`、终评失败版本回滚不变。实测无孤儿行，恢复后作答、任务、发件箱各 1 行且投递成功。记录：[reports/risk-transaction.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/risk-transaction.md)
- **权限（脚本）**：以未登录请求、A/B 班账号跨班读写资料与检索、学生调用教师终评及无凭据请求内部指标重放，断言未登录 401、跨班单资源与不存在同形 404 且检索 0 命中、越权写入 403 且数据库无副作用、审计 503 无业务写入。实测全部通过。记录：[reports/risk-authz.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/risk-authz.md)

一键聚合复跑命令（由 `apitest/check_risks.py` 编排，三项均输出 `PASS` 且退出码 0）：

```sh
COMPOSE_ENV_FILES=.env.test make check-risks
```

## 5 门禁与演示

本地与 CI（`.github/workflows/quality.yml`）复用同一套命令入口。正常入口退出 `0`（其中 `make check` 覆盖五包 Go 语句覆盖率：`chunking` 98.80%、`config` 85.34%、`observability` 100.00%、`subjects` 100.00%、`runtimehttp` 70.59%，前端 12 项测试、19 项 OpenSpec、OpenAPI 一致性、报告防漂移校验与 26 组 API 回归；`make check-security` 的 SEC-05 密钥命中、npm 漏洞与 Go 可达通告均为 0），两条预期红灯反证命令均在隔离临时副本触发目标失败并退出 `2` 且不污染工作树：[红绿记录](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/gate-red-green.md) · [空目录启动与异机复现](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/boot-reproduce.md) · [运行观测与告警](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/observe-alert.md)

```sh
COMPOSE_ENV_FILES=.env.test make check
COMPOSE_ENV_FILES=.env.test make check-security
COMPOSE_ENV_FILES=.env.test make check-risks
make prove-gate-red
SECURITY_PROVE_RED=1 make check-security
make check-report
```

- **平台 CI 运行号**：[#1 红 46889275587](https://github.com/Hai-Story/team-campusclaw/actions/runs/46889275587) → [#2 绿 46895683391](https://github.com/Hai-Story/team-campusclaw/actions/runs/46895683391)（先红拦下 Linux OpenAPI 排序漂移并跳过制品，修复后全绿并上传校验和镜像）；主干 [#6 重试绿 47852881533](https://github.com/Hai-Story/team-campusclaw/actions/runs/47852881533/attempts/2)、[#10 绿 48024817576](https://github.com/Hai-Story/team-campusclaw/actions/runs/48024817576)、[#20 绿 48047182083](https://github.com/Hai-Story/team-campusclaw/actions/runs/48047182083) 与 [PR #9 CI #22 绿 48054116863](https://github.com/Hai-Story/team-campusclaw/actions/runs/48054116863) 均全绿通过。
- **主干保护生效证据**：[main 保护生效核实与红灯 PR #6 阻断实证](https://github.com/Hai-Story/team-campusclaw/blob/main/docs/lesson-07/repository-settings.md#%E7%94%9F%E6%95%88%E9%AA%8C%E8%AF%81)（GitHub API 核实 `protected=true`、必需检查 `quality-and-images`、至少 1 名非作者审批、`enforce_admins=true`；临时红灯 [PR #6](https://github.com/Hai-Story/team-campusclaw/pull/6) / [Run #12 红 48035785973](https://github.com/Hai-Story/team-campusclaw/actions/runs/48035785973) 实测返回 `mergeable_state=blocked` 后关闭删分支；[PR #7](https://github.com/Hai-Story/team-campusclaw/pull/7)、[PR #8](https://github.com/Hai-Story/team-campusclaw/pull/8)、[PR #9](https://github.com/Hai-Story/team-campusclaw/pull/9) 均在主干保护与非作者批准下合入，详情见 [平台复核](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/pipeline.md#%E5%B9%B3%E5%8F%B0%E5%A4%8D%E6%A0%B8)）。
- **容器交付与演示录屏**：应用镜像采用多阶段构建并写入 OCI revision 标签，两台机器空目录启动 `/live` 与 `/health` 均返回 200；本机运维面板（`http://127.0.0.1:19090`）实测停启 Qdrant 后 `/health` 经 `200 → 503 → 200` 且告警触发与自动恢复。2 分 57 秒高清字幕演示录屏按报告顺序展示仓库与主干保护、依次执行上述验证命令及真实退出码，并接入真实课程大模型走通智能备课、知识图谱、智能命题入库、作业发布、学生智能体 SSE 对话、讲题模拟、提交作答（202）→ 后台初判 → 错题讲解与间隔复习、教师终评与学情审计、以及 B 班 0 命中与跨班同形 404 隔离全流程（演示走查细节另见 [reports/feedback.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/feedback.md)）。

## 6 复盘

代价最大的一次返工是**数学作业列表首页查询的复合索引改造与全链路回归**。在同班 40,000 条其他学科历史作业加 24 条数学作业的固定数据集上压测时，旧索引 `idx_grade_assignments_class(class_id, id)` 未包含学科列，MySQL `EXPLAIN` 估算需倒序扫描 19,880 行，导致 20 并发下 P95 升至 1322.96 ms、吞吐停在 32.50 次/秒并提前进入饱和。团队按在线 DDL（`ALGORITHM=INPLACE, LOCK=NONE`）通过 `backend/internal/grading/migrations/006_assignment_subject_index.sql` 新增复合索引 `idx_grade_assignment_subject(class_id, subject, id)`，验证旧镜像保留新索引回退读取兼容后，以同一脚本 `apitest/bench_delivery.py` 同参数复测结果如下：

| 指标（20 并发，持续 60 秒） | 改造前（旧索引） | 改造后（复合索引） | 变化与结论 |
| --- | --- | --- | --- |
| `EXPLAIN` 命中索引 | `idx_grade_assignments_class` | `idx_grade_assignment_subject` | 覆盖 `(class_id, subject, id)` |
| 候选行估值 | 19,880 行 | 24 行 | 避免跨学科无效回扫 |
| 作业查询 P95 | 1322.96 ms | 233.13 ms | 下降 82.4% |
| 作业查询吞吐 | 32.50 次/秒 | 199.72 次/秒 | 提升约 6.1 倍，原饱和信号消除 |
| 请求错误率 | 0.000% | 0.000% | 旧镜像回退读取与五表校验不变 |

这次返工付出了重建压测基线、补做旧镜像回退校验和新增索引写入维护的代价，也暴露出靠后期压测才发现查询缺索引的滞后性。为此，团队将作业与审计两条分页 SQL 提取为 Go 常量并固化为常驻用例 `apitest/cases/api/query-plans/GET.py`（实测 0.543 秒，作业和审计估算扫描 24 与 31 行，无 `ALL` 全表扫描）挂进 `make check`，在合并前拦截索引退化。完整压测数据与归因见 [reports/bench.md](https://github.com/Hai-Story/team-campusclaw/blob/main/reports/bench.md#%E5%BD%92%E5%9B%A0%E4%B8%8E%E5%AE%B9%E9%87%8F)。

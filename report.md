# CampusClaw 项目报告

**项目**　CampusClaw 中小学教研智能体\
**成员与分工**　曾钰杰制定规约与核查规则，见 `openspec/changes/`、`harness/rules/` 与 `reports/review-05.md`。\
郑靖炫开发容器交付与接口文档生成，见 `.github/workflows/quality.yml`、`scripts/generate_openapi.py` 与 `reports/pipeline.md`。\
张海峰负责验收与压测，见 `apitest/`、`reports/bench.md` 和三份风险记录。\
**仓库**　[Hai-Story/team-campusclaw](https://github.com/Hai-Story/team-campusclaw)\
**三分钟内录屏网盘链接** 待填\
**Harness**　Codex 加载 `AGENTS.md`，Cursor 加载 `.cursor/rules/campusclaw-review.mdc`。\
**支撑记录**　[reports/](reports/)　**提交日期**　2026-12-09\

## 1 一句话介绍

CampusClaw 帮助中小学教师按班级备课、布置和复核作业，也让学生在提交后查看批改反馈并复习错题。

## 2 AI 写了什么

代码与 OpenSpec 规约由 AI 生成。其他 AI 产出如下。

| 产出 | 内容与路径 |
| --- | --- |
| 规则 | 七类核查、判据与评审要求，见 `AGENTS.md`、`.cursor/rules/campusclaw-review.mdc` 和 `harness/rules/08-review.md` |
| 用例 | 五包边界单测见 `backend/internal/{chunking,config,observability,subjects,runtimehttp}/`，作答、终评、分页计划与权限回归见 `apitest/cases/` |
| 评审 | 自审发现、历史红项与人工确认见 `reports/review-{01,02,03,04,05}.md` |
| 三查 | 并发接管、作答事务与审计权限由 `apitest/check_risks.py` 编排，结果见第 4 节 |
| 压测 | 固定负载下复测查询索引前后，见 `apitest/bench_delivery.py`、`reports/bench.md` |
| 门禁 | 回归、安全、分包覆盖与隔离红灯，见 `Makefile`、`scripts/check_go_coverage.py`、`scripts/prove_gate_red.py` |
| 证据核查 | 核对路径、命令、场景、核查表和待填项，见 `scripts/verify_report_evidence.py`、`scripts/test_verify_report_evidence.py` |
| README | 启动、隔离演示、模型评测和运行观测见 `README.md` |

下表由 [harness/rules/08-review.md](harness/rules/08-review.md#代码核查) 同步。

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

| # | 用什么手段查 | 查了什么 | 怎么判的 | 结果 |
| --- | --- | --- | --- | --- |
| 01 | AI 自审、脚本、独立复测 | 终评冲突与跨班边界 | 同形 404，拒绝无写入，旧版本返回 409 | 三条独立复测通过，依赖与审计字段红项另已复验。[reports/review-01.md](reports/review-01.md) |
| 02 | AI 自审、脚本 | 审计预留和批改尝试 | 预留失败不增加尝试数 | 发现计数被消耗，按运行令牌释放后实测为 0。[reports/review-02.md](reports/review-02.md) |
| 03 | AI 复审、脚本故障注入 | 审计依赖与消费恢复 | 返回 503、业务数据不变、原任务可恢复 | 发现移表故障被迁移抵消，换约束反例后回归通过。[reports/review-03.md](reports/review-03.md) |
| 04 | AI 自审、脚本 | OpenAPI 一致性及检索负载 | 公开接口与实现一致，报告保留同档结果 | 内部路由误报修复，检索 503 在独立复测中未再出现。[reports/review-04.md](reports/review-04.md) |
| 05 | 人工确认、脚本 | 成绩口径、单/多题契约与检查范围 | 终评优先、旧接口兼容、五包独立下限与两条分页计划 | 约定写入 `harness/rules/07-data.md`、`harness/rules/02-backend.md`、`harness/rules/04-testing.md`，并由终评、诊断、整卷、覆盖率及查询计划用例守门。[reports/review-05.md](reports/review-05.md) |

## 4 高风险三查

- **并发**　脚本重放租约接管和重复投递。要求过期执行的写入丢弃，接管后只留一份结果。实测只保留 1 份。[reports/risk-concurrency.md](reports/risk-concurrency.md)
- **事务**　脚本让作答受理中途失败并恢复。要求无孤儿行，重试后作答、任务、发件箱各一条。实测符合判据。[reports/risk-transaction.md](reports/risk-transaction.md)
- **权限**　脚本用两班账号及审计失败检查读取和写入。要求同形 404、角色拒绝、失败无业务副作用。实测均通过。[reports/risk-authz.md](reports/risk-authz.md)

`COMPOSE_ENV_FILES=.env.test make check-risks`

## 5 门禁与演示

在两部分合齐的隔离栈中复跑下列命令。两个预期红灯命令各自退出 2，其余为 0。录屏在三分钟内展示命令结果及学生提交、后台初判和教师终评。[红绿证据](reports/gate-red-green.md) · [运行与演示步骤](reports/boot-reproduce.md) · [流水线](reports/pipeline.md)

```sh
COMPOSE_ENV_FILES=.env.test make check
COMPOSE_ENV_FILES=.env.test make check-security
make prove-gate-red
SECURITY_PROVE_RED=1 make check-security
make check-report
```

**平台 CI 运行号** [#1 红 46889275587](https://github.com/Hai-Story/team-campusclaw/actions/runs/46889275587) → [#2 绿 46895683391](https://github.com/Hai-Story/team-campusclaw/actions/runs/46895683391)，[main #6 重试绿 47852881533](https://github.com/Hai-Story/team-campusclaw/actions/runs/47852881533/attempts/2)，[main #10 绿 48024817576](https://github.com/Hai-Story/team-campusclaw/actions/runs/48024817576)。\
**主干保护生效证据** [main 保护生效核实与红灯 PR #6 阻断实证](docs/lesson-07/repository-settings.md#生效验证)（`protected=true`，[PR #6](https://github.com/Hai-Story/team-campusclaw/pull/6) / [Run #12 红 48035785973](https://github.com/Hai-Story/team-campusclaw/actions/runs/48035785973) `mergeable_state=blocked` 已关闭）。\
**真实用户反馈一** 待填。\
**真实用户反馈二** 待填。\
**真实用户反馈三** 待填。[反馈记录](reports/feedback.md)

## 6 复盘

代价最大的一次返工是数学作业首页。旧索引须在同班 40,000 条他科作业和 24 条数学作业中再按学科筛选。增加班级、学科、ID 复合索引后，候选行估值从 19,880 降到 24，20 并发 P95 从 1322.96 ms 降到 233.13 ms。变更增加建索引所需时间、空间及写入维护。确认迁移重跑与回退后，把索引前缀、有界扫描和分页结果写入常驻用例。[reports/bench.md](reports/bench.md#归因与容量)

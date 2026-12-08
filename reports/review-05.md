# 第 11 课确认与回归

项目已确认即时错题与正式统计的口径、单题与多题的接口约定，以及覆盖率和索引检查的范围。下表逐条记录如何将确认结果固化为规则和用例。第 11 课的非作者批准、独立复测和主干保护按平台或人员记录核对。

| 手段 | 对象 | 判据 | 结果 |
| --- | --- | --- | --- |
| 确认统计口径后，对照 A8-S1、A8-S3 和 F3-S1，重放单题终评与诊断 | 即时错题与正式统计 | 即时反馈取最新作答的有效判定，教师终评优先。正式统计只取最新作答的教师最新终评，AI 初判与旧版本不入样 | 四种判断组合通过，迟到初判未覆盖教师结果。诊断排除初判和旧版本，新未终评作答排除上次终评。[数据规则](../harness/rules/07-data.md#错题反馈与正式统计) |
| 确认旧接口兼容约定后，重放单题受理和整卷，再核对下游逐题结果 | 单题兼容与多题结果复用 | 单题继续沿用原契约。多题逐题终评齐全后汇成正式总分，错题和诊断消费同一逐题结果 | 单题受理通过 202 和原返回契约。整卷未终评齐全时无正式总分，确认后汇总当前逐题终评，错题和诊断读取相同结果。[后端规则](../harness/rules/02-backend.md#单题与多题作业) |
| 分包计量 Go 语句，合成数据更新统计后检查业务 SQL 计划，另跑原安全门禁 | 覆盖规模、查询索引与安全阈值 | 覆盖率仅管五个纯逻辑包。执行计划检查实际复合索引及候选行数。保留原安全阈值和范围 | 已固化到[测试规则](../harness/rules/04-testing.md#第-11-课回归判据)及 F1-S2、F2-S1、F3-S2。当前运行情况见[门禁证据](gate-red-green.md)和[压测](bench.md)。 |

在独立测试栈复跑适用用例。

```bash
python3 apitest/run_all.py --suite api --case api/submissions/review/PUT.py
python3 apitest/run_all.py --suite api --case api/learning-diagnosis/GET.py
python3 apitest/run_all.py --suite api --case api/assignments/POST.py
python3 apitest/run_all.py --suite api --case api/published-papers/POST.py
make check-coverage
python3 apitest/run_all.py --suite api --case api/query-plans/GET.py
COMPOSE_ENV_FILES=.env.test make check-security
```

## 2026-12-02 隔离副本自审

| 维度 | 对象、判据与状态 |
| --- | --- |
| 需求覆盖率 | F1–F6 已关联验证任务。19 个变更严格校验通过，26 组 API 回归通过。 |
| 需求一致性 | 作业和审计的查询仅提取原语句。OpenAPI 检查退出 0，教学规则与历史证据可回查。 |
| 失败路径 | 合成的业务断言和安全扫描均触发预期红灯。报告拒绝坏引用和核查表漂移。 |
| 查询性能 | 两条实际分页 SQL 分别命中学科复合索引和审计时间索引。估算扫描 24 和 31 行，均读到预期的第二页。 |
| 重复代码 | 计划用例共用 Go SQL 常量，三查复用现有接口用例。相关文件经本地差异自查。 |
| 安全风险 | SEC-01–04、SEC-07 和安全用例均通过。资产命中 0，npm 通告 0，Go 可达通告 0。 |
| 并发、事务与一致性 | 专用栈三查均通过。重投保留 1 份结果，事务故障无孤儿行，拒绝访问无业务写入。 |

非作者批准与至少两项独立复测待确认。新基线实跑见[门禁证据](gate-red-green.md)，平台运行见[流水线](pipeline.md#平台复核)。

## 2026-12-08 非作者独立复测

日期：2026-12-08。环境：全新 ASCII 临时检出、独立空数据卷，macOS 26.6、Apple M5、arm64，Docker 29.7.2、Docker Compose 5.5.1、Node 24.23.0，实例 `zheng-recheck`。受测基线：最新 `main` 提交 `bf7abac3c24d886e76f637062b1919e64878c8f2`。

| 手段 | 对象 | 判据 | 实际退出与结果 |
| --- | --- | --- | --- |
| 完整重跑 `COMPOSE_ENV_FILES=.env.test make check-risks` | 并发、事务、权限与审计副作用 | 三项分别 PASS，失败不被其他项掩盖 | 退出 0；并发、事务、权限依次为 `PASS`，分别保留 1 份结果、无孤儿行、同形 404 且无越权写入 |
| 重跑 `COMPOSE_ENV_FILES=.env.test python3 apitest/run_all.py --case api/delivery/GET.py` | 交付主路径 | 登录、提交、异步完成、跨班隔离与审计均符合约定 | 退出 0；登录 200、提交 202、任务 `pending→running→succeeded`、跨班详情 404、检索命中 0、审计匹配 |

该结果覆盖 F4-S1 与交付主路径，属于独立成员异机非作者复验；自动门禁和本次复跑不代替 GitHub 上的人工 Approve，也不改变本轮三名真实使用者反馈与录屏的待补状态。

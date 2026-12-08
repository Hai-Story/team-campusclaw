> **四要素速查**
>
> **手段** 原作业和作答接口用例注入事务约束故障、重放中继停启并查库。**对象** 提交、任务与发件箱。**判据** 503 后无孤儿行，恢复可再次受理并按原标识投递。**结果** 第 10 课记录为通过，本轮见[入口实跑](#2026-12-02-第-11-课入口实跑)。
>
> **现行入口** `COMPOSE_ENV_FILES=.env.test make check-risks`，检查“作答事务回滚/恢复”摘要，对应 A2-S2/S3 与 F4-S1。

# 事务与投递复现

> [2026-11-07 独立复测](review-01.md#2026-11-07-集成与独立复测)

日期：2026-11-05。受测HEAD：`ba61ce5f639fa45f40e566be171e26b67bc42847`，含本次回归更改；接口运行器退出0。

手段：真实MySQL约束故障、并发幂等请求、停止relay与代理；在事务失败前后查询提交/任务/发件箱行数。用例只允许隔离环境。

对象：受理三写原子性、初始事件唯一、代理恢复后继续处理、结果落库与ACK顺序（A2-S2/S3/S4、A3-S2）。

判据：同键同内容返回同任务，同键不同内容409；发件箱写失败返回503且三表无残留；relay停机仍202，事件pending且publish_attempts=0，恢复后published；结果事务成功后才ACK。

```bash
python3 apitest/run_all.py --case assignments
python3 apitest/run_all.py --case submissions
python3 apitest/run_all.py --case tasks
```

实际：连续及并发重复请求只有提交/任务/初始事件各1行，同键不同答案409。临时增加NOT NULL无默认值的测试列使发件箱写失败，返回503，三表无孤儿；finally移除测试列后可正常提交。用例仅在专用环境运行，不在真实库执行DDL故障注入。

停止relay受理后为`pending/0`，恢复后为`published/1`，最终提交/任务/成绩各1行、AI初判正确，未生成分数。代理停止时受理仍202，恢复后成功。迁移重复执行2次通过。结果和succeeded在同一事务，提交后ACK；确认前中断与过期租约重投见并发记录。判定：**通过**。

发布确认与发件箱状态更新不是跨系统原子事务，允许重投；结果唯一键及租约校验吸收重复。数据库或消息代理灾难恢复仍需另行备份演练。

终评事务：同一提交版本先锁定提交、比较版本、更新当前终评并追加历史。review用例在历史表增加临时约束，使历史写入失败，实测503且当前版本与历史数量均保持4；恢复约束后可继续终评。

## 2026-11-23 交付回归

- 手段与对象：在本机隔离栈运行 `python3 apitest/run_all.py --case api/assignments/POST.py` 与 `python3 apitest/run_all.py --case api/submissions/POST.py`，核对受理事务的作答、任务、发件箱。
- 判据：故障时无孤儿行。成功后每表一行，投递器暂停时消息待发送，恢复后按原标识投递。
- 结果：两组在 `make check` 中通过。失败后无孤儿行，成功后各 1 行。中继恢复前后发件箱由 pending 更新为 published。此次索引扩展的重复迁移与回退见[压测记录](bench.md)。

2026-12-02 专项验收沿用上述事务实测。[本地验收范围](delivery-matrix.md#2026-12-02-本地验收)

## 2026-12-02 第 11 课入口实跑

依赖不可达反例退出 2，事务项报告 Docker 不可达。在专用合成数据栈运行 `COMPOSE_ENV_FILES=.env.test make check-risks`，退出 0，事务项为 `PASS`。故障回滚后无孤儿行，恢复成功后作答、任务、发件箱各 1 行。暂停中继时发件箱为 pending 且尝试 0 次，恢复后为 published 且尝试 1 次。

## 2026-12-08 主干重放复验

基于 `f98b16c` 的隔离栈运行 `COMPOSE_ENV_FILES=.env.test make check-risks`，退出 0。本项为 `PASS 作答事务回滚/恢复`。事务失败无孤儿行，恢复后三表各 1 行，发件箱状态从 pending 到 published。指定不可达 Docker 端点后，本项报告 FAIL，三查入口退出 2。

## 2026-12-08 异机非作者独立复跑

日期：2026-12-08。环境：全新 ASCII 临时检出、独立空数据卷，macOS 26.6、Apple M5、arm64，Docker 29.7.2、Docker Compose 5.5.1，隔离实例 `zheng-recheck`。受测基线：`bf7abac3c24d886e76f637062b1919e64878c8f2`。

手段：执行 `COMPOSE_ENV_FILES=.env.test make check-risks` 的完整三查入口，并用全量 API 中的受理、任务和发件箱结果复核事务副作用。对象：作答、任务与发件箱同事务受理、故障回滚和中继恢复，对应 F4-S1、A2-S2/S3。判据：失败后无孤儿行，恢复后三表各一行，发件箱由 pending 变为 published。

实际退出：`make check-risks` 为 0。本项输出 `PASS 作答事务回滚/恢复（assignments=0，submissions=0）`；全量运行同时记录事务三表行数为 1/1/1、中继恢复后的发件箱为 published 且尝试 1 次。

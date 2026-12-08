> **四要素速查**
>
> **手段** 原任务接口用例重放停启、租约接管、进程中断和重投。**对象** 并发领取与结果唯一性。**判据** 过期执行写入被丢弃，接管成功且只保留一份结果。**结果** 第 10 课记录为通过，本轮见[入口实跑](#2026-12-02-第-11-课入口实跑)。
>
> **现行入口** `COMPOSE_ENV_FILES=.env.test make check-risks`，检查“并发租约/重投”摘要，对应 A3-S2/S3 与 F4-S1。

# 并发与重投复现

> [2026-11-07 独立复测](review-01.md#2026-11-07-集成与独立复测)

日期：2026-11-05。受测HEAD：`ba61ce5f639fa45f40e566be171e26b67bc42847`，含本次回归更改；接口运行器退出0。

手段：`apitest/cases/api/tasks/GET.py`操作真实RabbitMQ与MySQL，停止/重启、强制终止worker、重复发布task_id，并用两个消费者与过期租约制造旧执行者回写竞争。数据全部为本次创建的合成作业。

对象：任务持久性、重复执行、结果唯一、租约接管与模型等待期间的API可用性（A3-S1/S2/S3）。

判据：停机时pending且无结果，恢复60秒内成功；中断后attempts增加，重复投递仍仅一份结果；旧run_token不得覆盖新结果；查询与新提交<1秒。

```bash
python3 apitest/run_all.py --case tasks
```

实际输出摘要：`stopped_consumer="pending then succeeded"`、`fenced_attempts=2`、`stale_writer="discarded"`、`crash_attempts=2`、`duplicate_results=1`，阻塞期间查询/提交均<1秒。完成后再发布同一task_id，AI判断与反馈不变。判定：**通过**。

失败观测：503/503/200在attempts=3成功；持续503在3次后failed，401在1次后failed，无成绩结果；两条本次死信事件均确认published。grade.dead保留累积消息，数量可因复测增加，不能把全队列累计值当作本次失败数量。查看`docker compose exec -T worker /app/grade-worker -queues`获取当前就绪数和消费者数；该命令不消费死信。

用例结束恢复一个worker及正常网关，不清空共享队列，不删除非本次数据。只保证本场景的一份生效结果，不宣称消息恰好投递一次或生产高可用。

终评并发另验：`python3 apitest/run_all.py --case review`，同一expected_version两请求实测200/409，仅成功版本追加历史；先终评后AI返回、完成后再重投均不覆盖教师结果。

## 2026-11-23 交付回归

- 手段与对象：在本机隔离栈执行 `python3 apitest/run_all.py --case api/tasks/GET.py`，全量中的同一用例组通过。
- 判据：消费者停启能恢复已受理任务。重复投递只留一份结果，租约失效后旧写入被拒，允许接管恢复。
- 结果：停消费者后 pending，恢复后 succeeded。重投后结果数为 1。接管和进程重启两类试验各显示 2 次执行尝试，过期执行的写入被丢弃。用例纳入 `make check`。

2026-12-02 专项验收沿用上述并发实测。[本地验收范围](delivery-matrix.md#2026-12-02-本地验收)

## 2026-12-02 第 11 课入口实跑

依赖不可达反例退出 2，并发项报告 Docker 不可达。在专用合成数据栈运行 `COMPOSE_ENV_FILES=.env.test make check-risks`，退出 0，并发项为 `PASS`。停止消费者时任务为 pending，恢复后为 succeeded。两类接管均记录 2 次尝试，过期写被丢弃，重投后结果数仍为 1。

## 2026-12-08 主干重放复验

基于 `f98b16c` 的隔离栈运行 `COMPOSE_ENV_FILES=.env.test make check-risks`，退出 0。本项为 `PASS 并发租约/重投`。消费者重投保留 1 份结果，过期作业写入被拒。指定不可达 Docker 端点后，本项报告 FAIL，三查入口退出 2。

## 2026-12-08 异机非作者独立复跑

日期：2026-12-08。环境：全新 ASCII 临时检出、独立空数据卷，macOS 26.6、Apple M5、arm64，Docker 29.7.2、Docker Compose 5.5.1，隔离实例 `zheng-recheck`。受测基线：`bf7abac3c24d886e76f637062b1919e64878c8f2`。

手段：执行 `COMPOSE_ENV_FILES=.env.test make check-risks` 的完整三查入口，读取并发子项的真实退出和摘要。对象：租约接管、过期写入 fencing、消费者重投与结果唯一性，对应 F4-S1、A3-S2/S3。判据：过期写被丢弃，接管和重投只保留一份生效结果。

实际退出：`make check-risks` 为 0。本项输出 `PASS 并发租约/重投（tasks=0）`；全量 API 的同组观测为两类接管各 2 次尝试、旧写入被拒、重投后结果数仍为 1。

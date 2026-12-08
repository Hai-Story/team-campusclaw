> **四要素速查**
>
> **手段** 复用 SEC-01–04 和审计接口，比较 HTTP 业务响应与数据库前后值。**对象** 跨班和角色边界、拒绝写入及审计故障。**判据** 匿名 401、角色无权 403、跨班与不存在同形 404，拒绝及审计失败无业务写入。**结果** 第 10 课记录为通过，本轮见[入口实跑](#2026-12-02-第-11-课入口实跑)。
>
> **现行入口** `COMPOSE_ENV_FILES=.env.test make check-risks`，检查“权限同形404/无写入”摘要，对应 A4-S2 与 F4-S1。SEC-07 继续由 `make check-security` 核查。

# 权限复现

> [2026-11-07 独立复测](review-01.md#2026-11-07-集成与独立复测)

日期：2026-11-05。受测HEAD：`ba61ce5f639fa45f40e566be171e26b67bc42847`，含本次回归与记录更改；隔离合成环境。

手段：`make precheck`中SEC-01至SEC-04的真实HTTP请求与数据库前后对照；仅使用隔离环境合成数据。

范围：未登录接口、跨班资料与检索、学生修改技能/智能体/模板、直接终评、提交成绩字段及跨班任务读取。

判据：未登录9个接口全部401；跨班与不存在详情同形404、关键字检索0条；三项配置写入403；客户端score字段400；拒绝后无业务写入。

实际：9/9为401；本班唯一词命中1条，跨班0条；跨班/不存在均404且业务响应相同；配置写入403/403/403且数据库不变；终评写入403，额外score字段400，跨班任务404，提交/初判/终评/历史数量不变。判定：**绿**。

复测：先按README启动、安装依赖，再运行：

```bash
make precheck
```

入口创建本次专属资料和作业，使用A教师、A1与B学生账号，自动登录并清理本次数据；不在命令行传递口令。查看SEC-02中的`cross_status=404`、`missing_status=404`、`business_response_equal=true`、`own_keyword_hits=1`、`foreign_keyword_hits=0`。脚本退出1、make退出2来自SEC-07日志缺字段，不能把它误记成权限失败。

关键字模式用于本次唯一词判据；本地恒定嵌入替身不验证语义检索质量。AI初判由worker写入，终评分数仅由本班教师写入。教师跨班终评404、学生终评403，以及并发版本和历史回滚，另由`python3 apitest/run_all.py --case review`复现。


## 2026-11-16 审计权限

日期：2026-11-16。HEAD `c0d35f0004f60a3a6ec7cac6827dc15061e9ba1a` 加本地工作树；源码及测试指纹 `92ad079a3cad936a48a28b19ee96acec52ffa1cfaee5d4a2defa9cdc7a2a4197`。未创建提交或推送。

`make precheck`退出0，原SEC-01至04及07复放通过；本轮持久审计、注入反例及真实SEC-08见[安全检查](security-fix-log.md)、[审计回查](audit-recheck.md)与[模型实验](sec08-experiment.md)。教师只查本班审计，学生403，跨班详情与不存在同形404；无业务数据变化。历史记录保留原受测范围，本段为本轮当前结果。

## 2026-11-23 交付回归

- 手段与对象：隔离 A/B 班跑 `python3 apitest/run_all.py --case api/delivery/GET.py`、窄屏浏览器走查与 `make check-security`。另用 `python3 apitest/observe_delivery.py` 核对内部采样边界。
- 判据：本班材料可读。另一班看到的单资源响应与不存在同形 404，通用检索无命中。学生写教师资源时 403，数据库前后相同。教学入口和缺少运维凭据均无聚合指标。
- 结果：各入口退出 0。跨班详情 404 同形，通用检索空，SEC-03/04 比较数据一致，教学入口与无凭据的内部采样均返回 404。见[启动复现](boot-reproduce.md)及[面板记录](observe-alert.md)。

2026-12-02 专项验收沿用上述权限实测。[本地验收范围](delivery-matrix.md#2026-12-02-本地验收)

## 2026-12-02 第 11 课入口实跑

依赖不可达反例退出 2，权限项报告 Docker 不可达。在专用合成数据栈运行 `COMPOSE_ENV_FILES=.env.test make check-risks`，退出 0，权限项为 `PASS`。SEC-01–04 全绿，审计接口验证 401、403 与同形 404；审计存储故障时业务处理前返回 503，存活探针仍为 200。

## 2026-12-08 主干重放复验

基于 `f98b16c` 的隔离栈运行 `COMPOSE_ENV_FILES=.env.test make check-risks`，退出 0。本项为 `PASS 权限同形404/无写入`。授权预检与审计脚本核对本班读取、同形 404、角色拒绝和故障前后的业务数据。指定不可达 Docker 端点后，本项报告 FAIL，三查入口退出 2。

权限预检注册独立清理回调，删除对话或资料失败时仍执行剩余清理。审计用例在停止消费者前进入恢复范围。单独复跑 `python3 apitest/security_precheck.py --authz-only`、`python3 apitest/security_precheck.py` 和 `python3 apitest/run_all.py --suite api --case api/audit-events/GET.py`，分别通过 4 项、5 项和 1 组。

## 2026-12-08 异机非作者独立复跑

日期：2026-12-08。环境：全新 ASCII 临时检出、独立空数据卷，macOS 26.6、Apple M5、arm64，Docker 29.7.2、Docker Compose 5.5.1，隔离实例 `zheng-recheck`。受测基线：`bf7abac3c24d886e76f637062b1919e64878c8f2`。

手段：执行 `COMPOSE_ENV_FILES=.env.test make check-risks` 的完整三查入口，并随后复跑交付主路径用例；核对 HTTP 业务信号、跨班与不存在响应和数据库副作用。对象：SEC-01–04 的匿名、角色、班级、终评写入和审计失败边界，以及交付主路径，对应 F4-S1、A4-S2。判据：未登录 401、无权 403、跨班和不存在同形 404，拒绝与审计故障均无约定外业务写入。

实际退出：`make check-risks` 为 0，本项输出 `PASS 权限同形404/无写入（SEC-01–04=0，audit-events=0）`。独立主路径用例退出 0，跨班详情 404、跨班检索命中 0；完整安全门禁另实测数据库不变、审计存储故障返回 503 且存活探针保持 200。

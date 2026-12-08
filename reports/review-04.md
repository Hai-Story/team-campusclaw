> **四要素速查**
>
> **手段** AI 自审、OpenAPI 差异脚本、隔离压测及重跑。**对象** 公共契约、作业列表索引与高并发检索。**判据** 公开接口文档与实现一致，查询用复合索引，同档保留 P95 与错误率。**结果** 内部运维路由曾被判作缺文档，修正排除后契约检查通过。原始检索一次 503，独立负载复跑未重现。[校验与复验](pipeline.md#合并基线复验) · [检索红项](bench.md#检索隔离复测)

# 交付变更自审

日期：2026-11-23。范围为 `2026-11-23-delivery-verification` 的 D1–D5。以下为代码自审、脚本与本机浏览器复核。平台记录与非作者确认单独留存。

| 核查对象 | 手段、对象和判据 | 实际结果 |
| --- | --- | --- |
| 接口入口 | 对照 D3、D5，复跑 `apitest/observe_delivery.py` 和 `apitest/cases/api/delivery/GET.py`，校验状态、会话、跨班和指标边界 | 提交 202。跨班及内部未授权读取 404，无他班内容 |
| 业务逻辑 | 核查任务状态、教师终评优先和告警恢复，按场景执行 `make check` 与运维演练 | 三个任务阶段可观测。终评保留。三次失败触发一次通知，同一通知恢复 |
| 数据库 | 在隔离库重跑索引迁移，带新增索引启动上一镜像，比较数据校验值 | 两次重跑仅一条版本记录，五表校验值相同，旧镜像读取成功 |
| 公共函数 | 对 Go 统计和 Python 告警聚合运行用例，核对 nearest-rank、空样本、断采、去重 | 定界及缺样表达通过。采样恢复后复位，通知持久化 |
| 错误处理 | 一次受控依赖中断与一次错误预期，核对 503、存活和非零退出 | 就绪告警送达并恢复，功能红轮退出 2，恢复后全量退出 0 |
| 安全 | `make check-security` 核查资产、日志和负向权限，观察器仅使用固定运维路径 | 资产无密钥命中，应用依赖扫描无命中。业务权限与同源限制复测通过 |
| 性能 | 合成压测两轮同参数，核对 SQL 计划与三个路径的 P95、吞吐和错误率 | 复合索引命中，20 并发查询 P95 约下降 82.4%。检索单次 503 及复跑结果见[压测](bench.md) |

## 发现及处置

1. 公共 OpenAPI 对照脚本最初把容器内部指标路径判成漏文档。脚本已明确排除这一个内部路径。公共路由的契约对照重新通过，Web 与内部无凭据请求均 404。涉及 `scripts/generate_openapi.py`、`deploy/nginx.conf` 与 D3-S1。
2. 运维镜像初次构建遇到基础镜像拉取超时。改用已有 Alpine 运行底座和 Python 3.12 系列包，再运行 `make image`，四项镜像均构建并通过版本核对。涉及 `deploy/observe/Dockerfile` 与 D2-S1。
3. 压测保留高并发检索的单次 503，按同一路径和档位隔离复跑，详见 D4-S1 的原始摘要及复测。结果用于定位容量，不外推教学运行环境。

并发、事务、权限分别见[并发](risk-concurrency.md)、[事务](risk-transaction.md)、[权限](risk-authz.md)。合并前仍需非作者复核与平台必需检查。

## 2026-12-02 复测与自审

依据[评审规则](../harness/rules/08-review.md)复核运行观测、压测与交付证据。[受测版本与结果](delivery-matrix.md#2026-12-02-本地验收)

| 维度 | 判据与结果 |
| --- | --- |
| 需求覆盖率 | 本地 D3-S1/S2 与 D4-S1 通过。D5-S2 的非作者、异机和真实反馈待补证，平台记录见[构建流程](pipeline.md#平台复核) |
| 需求一致性 | 保留现有 OpenAPI 排序修复，新增内部指标路由仍在教学入口返回 404 |
| 失败路径 | 实测依赖中断 503、存活 200、三次失败告警和恢复，未授权与非法参数断言通过 |
| 查询性能 | 同参数完整两轮，执行计划与全部吞吐、P95、错误数见本轮压测表 |
| 重复代码 | 观测与压测复用 apitest.common.Context 的隔离校验、请求与清理入口 |
| 安全风险 | 指标固定维度、内部令牌校验、教学反代拒绝该路径、回环端口；本次未重跑完整安全门禁 |
| 并发、事务与一致性 | 迁移持有命名锁，已建索引中断恢复连续两次通过，五表校验值及旧镜像读回一致 |

03 中 .env.example、.github/workflows/quality.yml、Makefile、README.md、apitest/observe_delivery.py、backend/cmd/server/main.go、backend/internal/auditlog/metrics.go、backend/internal/auditlog/metrics_test.go、backend/internal/curriculum/walk_http.go、backend/internal/runtimehttp/metrics.go、backend/internal/runtimehttp/metrics_test.go、deploy/nginx.conf、deploy/observe/Dockerfile、deploy/observe/collector.py、deploy/observe/dashboard.css、deploy/observe/dashboard.js、deploy/observe/index.html、deploy/observe/test_collector.py、docker-compose.yml、docs/configuration.md、scripts/dev_env.py、scripts/generate_openapi.py 均评为可用，依据为 D3 代码边界检查、镜像构建、对应测试与公共接口契约检查。浏览器视觉及平台执行继续由相应记录支持。

04 中 apitest/bench_delivery.py、backend/internal/grading/migrate.go、backend/internal/grading/migrations/006_assignment_subject_index.sql、docs/data-dictionary.md 均评为可用，依据为 D4 两轮压测、执行计划、迁移重跑与旧镜像兼容复测。

05 中 reports/bench.md、reports/boot-reproduce.md、reports/delivery-matrix.md、reports/feedback.md、reports/gate-red-green.md、reports/observe-alert.md、reports/pipeline.md、reports/review-04.md、reports/risk-authz.md、reports/risk-concurrency.md、reports/risk-transaction.md 均作为带来源及待完成事项的证据记录提交。非作者交叉评审保持待完成。

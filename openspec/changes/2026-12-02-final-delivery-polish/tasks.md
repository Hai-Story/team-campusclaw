## 1. 本地实现

- [x] 1.1 固定四件套及检查边界。Verify `openspec validate 2026-12-02-final-delivery-polish --strict` 与 `git diff --check`。
- [x] 1.2 补九科及公共包边界用例，测量五包语句覆盖并接入功能门禁（F1）。Verify `make check-coverage` 输出五包的实测绿灯。空 profile、全未执行和低于阈值的解析反例均非零。
- [x] 1.3 在 API 用例中守住作业及审计分页计划（F2）。Verify `python3 apitest/run_all.py --suite api --case api/query-plans/GET.py` 退出 0，核对索引、访问方式、行数和清理证据。
- [x] 1.4 同步七类评审表，固化三条已确认约定，补齐五份评审记录和历史红项去向（F3）。Verify 四处表逐字相同，四份原文逐字保留，规则、场景和终评、诊断、整卷入口相互对应。
- [x] 1.5 复用三类真实高风险检查并更新风险记录（F4）。Verify `COMPOSE_ENV_FILES=.env.test make check-risks` 三项通过；隔离依赖不可达时三项失败且退出非零。
- [x] 1.6 复用前端门禁验证独立业务红灯（F5）。Verify `make prove-gate-red` 因唯一目标断言输出 `EXPECTED_RED` 且非零；检查原文件字节和副本清理。
- [x] 1.7 完成根报告、README 和证据校验，接入现有 CI 路径（F6）。Verify `make check-report` 退出 0，逐一执行错误链接、路径、目标、场景、占位与表漂移的回归反例。

## 2. 证据与复核

- [x] 2.1 执行 `openspec validate --changes --strict`、`git diff --check`、`COMPOSE_ENV_FILES=.env.test make check`、`COMPOSE_ENV_FILES=.env.test make check-security`、`COMPOSE_ENV_FILES=.env.test make check-risks`、`make prove-gate-red`、`SECURITY_PROVE_RED=1 make check-security`、`make check-report`。Verify 正常入口退出 0，两条合成红灯触发目标检查并非零，实际结果追加到 `reports/`。
- [ ] 2.2 在 `report.md` 补齐平台 CI 运行号、主干保护生效证据和三分钟内录屏网盘链接。Verify 三项均有可回查的证据链接，录屏链接待填时保持本任务未勾选。非作者批准与独立复测由平台及支撑记录核实。

| 场景 | 任务、规则与证据 |
| --- | --- |
| F1-S1、F1-S2 | 1.2。`04-testing.md` 及 `reports/gate-red-green.md` |
| F2-S1、F2-S2 | 1.3。`02-backend.md`、`04-testing.md` 及 `reports/bench.md` |
| F3-S1、F3-S2 | 1.4。`07-data.md`、`08-review.md` 及 `reports/review-05.md` |
| F4-S1、F4-S2 | 1.5。`02-backend.md`、`03-security.md`、`07-data.md` 及三份风险记录 |
| F5-S1 | 1.6。`04-testing.md` 及 `reports/gate-red-green.md` |
| F6-S1、F6-S2 | 1.7、2.1、2.2。`05-ops.md`、`08-review.md` 及 `report.md` |

# 门禁红绿证明

日期：2026-11-16。HEAD `c0d35f0004f60a3a6ec7cac6827dc15061e9ba1a` 加本地工作树；源码及测试指纹 `92ad079a3cad936a48a28b19ee96acec52ffa1cfaee5d4a2defa9cdc7a2a4197`。未创建提交或推送。


| 运行 | 固定输入/范围 | 实际退出与输出 |
| --- | --- | --- |
| 红 | `SECURITY_PROVE_RED=1 make check-security`；临时目录内随机生成的合成扫描凭据，从未作为真实密钥使用，不写入工作树 | gitleaks退出1，make退出2；`{"gate":"RED","synthetic_fixture":true,"scanner_exit":1}` |
| 绿 | `make check`内调用正常`make check-security`；完整可达历史、工作树、运行前端、所选Compose日志，npm及backend/mcp-server扫描 | make退出0；SEC-05命中0，npm全部等级0，Go可达通告0/0，gate=GREEN |

红反例走真实gitleaks，不把固定return1当作扫描证明；正常门禁没有跳过检查。合成反例不进入常规工作树或资产报告。受测Compose项目见[资产基线](security-baseline.md)。两次输出留于本机output/security-audit-20261116/gate-red.log与full-check.log；脚本返回码另有gate-red.json。代码保持未提交，因此此处记录实际HEAD和工作树指纹，不虚构“修复提交号”。


## 功能门禁变异

2026-11-23，本机独立检出与合成数据。红轮使用源码树 `75336a6914864f6e4b70ffd86b214d493db7e16e`，在 `apitest/cases/api/delivery/GET.py` 第 24 行把提交受理的预期状态从 202 改成 203。只在独立副本变异。

```text
FAIL cases/api/delivery/GET.py {"error": "AssertionError: ", "line": 24, "file": "GET.py"}
make: *** [check] Error 1
```

`COMPOSE_ENV_FILES=.env.test make check` 红轮退出 2。恢复 202 后，在同类隔离环境执行完整实现的同一入口。与变异相关的断言字节相同。绿轮退出 0，25 个 API 用例组、12 个前端测试、18 项现行 OpenSpec 及 Go 检查通过。独立的观察器单元用例通过。

```text
PASS cases/api/delivery/GET.py {"login": 200, "submit": 202, "task": ["pending", "running", "succeeded"], "cross_class_detail": 404, "cross_class_hits": 0, "audit": "matched"}
Totals: 18 passed, 0 failed (18 items)
```

同轮 `COMPOSE_ENV_FILES=.env.test make check-security` 退出 0。资产检查 SEC-05 命中 0，npm 高危和严重均为 0，Go 两个模块可达通告各 0。安全接口用例与 SEC-01、02、03、04、07 均通过。2026-12-02 的平台红绿记录与主干保护待核项见[平台复核](pipeline.md#平台复核)。

## 2026-12-02 第 11 课功能红灯

在第 10 课基线树 `516e1866841272ff6209bca83adada6badc54af6` 之上的第 11 课工作树运行 `make prove-gate-red`。初跑 npm 两个配置来源重名，基准阶段退出 2，判为 `UNEXPECTED_ERROR`。改用副本内各自独立的配置路径后重跑。

```text
BASELINE_GREEN check-frontend gate_exit=0
EXPECTED_RED frontend/tests/grading.test.mjs:30 actual=false expected=true gate_exit=2
```

外层 make 退出 2，证明脚本退出 1。复核原断言文件字节一致，临时副本已清理。绿轮范围为现有前端构建与行为用例。

## 2026-12-02 第 11 课本地验证

在第 10 课基线树 `516e1866841272ff6209bca83adada6badc54af6` 的独立副本复测第 11 课增量。接口使用独立 Compose、MySQL、RabbitMQ 和本地模型替身。依赖不可达时，门禁按错误退出，三查分别报告依赖失败。下表为专用栈的实测。

| 命令 | 实际退出 | 观察结果 |
| --- | --- | --- |
| `openspec validate --changes --strict` | 0 | 19 项变更通过 |
| `COMPOSE_ENV_FILES=.env.test make check` | 0 | Go、前端 12 组用例、OpenSpec、OpenAPI、运行观测、26 组 API 回归均通过 |
| `COMPOSE_ENV_FILES=.env.test make check-security` | 0 | SEC-05 命中 0，npm 通告 0，Go 两个模块可达通告均为 0。安全接口及 SEC-01–04、SEC-07 均通过 |
| `COMPOSE_ENV_FILES=.env.test make check-risks` | 0 | 并发、事务、权限三项分别输出 `PASS` |
| `make prove-gate-red` | 2（预期） | 基准前端门禁退出 0，变异后第 30 行断言实际失败，输出 `EXPECTED_RED` |
| `SECURITY_PROVE_RED=1 make check-security` | 2（预期） | 临时合成样本令扫描器实际退出 1，输出 `gate=RED` |
| `make check-report` | 0 | 引用和三处核查表通过，5 组反例测试通过，另列 6 个待填字段 |
| `git diff --check` | 0 | 工作区相对暂存基线的空白检查通过 |

两条红灯执行前后的工作树指纹相同，临时副本均已清理。覆盖率首轮因 `config` 为 83.62%、`runtimehttp` 为 65.36% 退出 2。补配置缺省解析、HTTP 状态和审计依赖失败断言后，`make check-coverage` 退出 0。下限保持 93%、85%、95%、100%、70%，按 `chunking`、`config`、`observability`、`subjects`、`runtimehttp` 顺序实测 98.80%、85.34%、100.00%、100.00%、70.59%。

## 2026-12-08 主干重放复验

基线 `f98b16c`，独立空卷 Compose，macOS 上的 Linux ARM64 容器，Docker 29.8.0、MySQL 8.0.46、本地模型替身。按下表验证第 11 课完整增量。

| 命令 | 退出 | 实测 |
| --- | ---: | --- |
| `openspec validate --changes --strict`、`git diff --check` | 0 | 19 项变更，差异检查通过 |
| `COMPOSE_ENV_FILES=.env.test make check` | 0 | 五包覆盖率达标，前端 12 组、观测单测、OpenAPI、26 组 API 回归及证据检查通过 |
| `COMPOSE_ENV_FILES=.env.test make check-security` | 0 | SEC-05 命中 0，npm 通告 0，两个 Go 模块可达通告 0。安全用例与 SEC-01–04、SEC-07 通过 |
| `COMPOSE_ENV_FILES=.env.test make check-risks` | 0 | 并发、事务、权限各为 PASS。另隔离 Docker 不可达时报告三项 FAIL，退出 2 |
| `make prove-gate-red` | 2 | 基准前端门禁退出 0，变异输出 `EXPECTED_RED frontend/tests/grading.test.mjs:30 actual=false expected=true gate_exit=2` |
| `SECURITY_PROVE_RED=1 make check-security` | 2 | 合成样本使扫描器退出 1，结果为 RED |
| `make check-report` | 0 | README、报告链接、场景、路径、命令和四处核查表通过，列出 5 个待填项 |
| `python3 -m unittest discover -s scripts -p 'test_*.py' -v` | 0 | 8 组 Python 测试通过 |

两个红灯各自核对受测仓库文件指纹相同，临时探针目录为空。空、非法、未执行、低于下限的覆盖 profile 被拒。覆盖率实测如下。

| 包 | 下限 | 命中语句 |
| --- | ---: | ---: |
| `chunking` | 93% | 82/83（98.80%） |
| `config` | 85% | 99/116（85.34%） |
| `observability` | 95% | 78/78（100.00%） |
| `subjects` | 100% | 12/12（100.00%） |
| `runtimehttp` | 70% | 108/153（70.59%） |

## 交接批次复验状态

2026-12-08，在全新临时检出以基线提交 `869ef0b788300a358929e752caa2cf41b4dc1bde` 应用补丁（候验树 `47ee16c6b3b4e9599518d993a9032fd077c118bf`），并在 Docker 29.8.0、MySQL 8.0.46 隔离栈（实例 `l11-review`、端口 `18184`、本地模型替身）完成全量复跑。全部门禁命令均按原阈值与原断言通过，任务 `1.5` 与 `2.1` 已勾选，`2.2` 保持待办。

| 命令 | 退出码 | 实测结果 |
| --- | ---: | --- |
| `openspec validate --changes --strict` | 0 | 19 项变更全部通过 |
| `git diff --check` | 0 | 空白与行尾检查通过 |
| `COMPOSE_ENV_FILES=.env.test make check` | 0 | 五包 Go 覆盖率达标（`chunking` 82/83 98.80%、`config` 99/116 85.34%、`observability` 78/78 100.00%、`subjects` 12/12 100.00%、`runtimehttp` 108/153 70.59%）、前端 12 组用例、报告校验、观测单测、OpenSpec/OpenAPI 与 26 组 API 回归全部通过（题库列表 P95 实测 4.06 ms） |
| `COMPOSE_ENV_FILES=.env.test make check-security` | 0 | 切换 `npm_config_registry=https://registry.npmjs.org` 绕开镜像站未实现的审计接口后，SEC-05 命中 0、npm 漏洞 0、Go 两模块可达通告 0，安全用例与 SEC-01–04、SEC-07 全绿；执行后已还原 `reports/security-baseline.md` 工作区改动 |
| `COMPOSE_ENV_FILES=.env.test make check-risks` | 0 | `并发租约/重投`、`作答事务回滚/恢复`、`权限同形404/无写入` 三项均输出 `PASS` |
| `COMPOSE_ENV_FILES=.env.test python3 apitest/run_all.py --suite api --case api/query-plans/GET.py`（连续两次） | 0 / 0 | 两次均通过；`idx_grade_assignment_subject`（`ref`、24 行）与 `audit_class_time`（`range`、31 行）无 `ALL` 全表扫描，合成记录清理余量为 0 |
| `make check-report` | 0 | 四处七类核查表一致，报告与引用校验通过，准确列出 5 项待填字段 |
| `python3 -m unittest discover -s scripts -p 'test_*.py' -v` | 0 | 8 组 Python 单测全部通过 |
| `make prove-gate-red` | 2 | 基准前端门禁退出 0，变异后第 30 行断言输出 `EXPECTED_RED`（外层退出 2）；`frontend/tests/grading.test.mjs` 校验和前后一致且无残留临时目录 |
| `SECURITY_PROVE_RED=1 make check-security` | 2 | 合成样本令扫描器退出 1，输出 `gate=RED`（外层退出 2），工作树无污染 |

## 2026-12-08 异机完整门禁与双红灯复跑

日期：2026-12-08。环境：全新纯 ASCII 临时检出、独立空数据卷，macOS 26.6、Apple M5、arm64，Docker 29.7.2、Docker Compose 5.5.1，Node 24.23.0；实例 `zheng-recheck`、端口 `18186`、Compose 项目 `campusclaw-team-test-zheng-recheck`。受测基线：最新 `main` 提交 `bf7abac3c24d886e76f637062b1919e64878c8f2`，其历史包含合入提交 `511b23b2a1f916bed9f9410c5a5a6956796c6d29`。手段：从空目录克隆并重建隔离栈，实际执行下表全部门禁；对象：约定、代码、前端、五包覆盖、26 组 API、安全负向、三类风险、主路径和两个独立红灯；判据：正常入口为 0，业务与安全红灯各自非零且前后工作树指纹不变。

下表 Make 入口均在 Node 24.23.0 的 `npm exec --package=node@24` 包装环境中执行，内部命令未替换或放宽。

| 命令 | 实际退出 | 实测观察 |
| --- | ---: | --- |
| `openspec validate --changes --strict` | 0 | 19 项变更通过 |
| `git diff --check` | 0 | 无空白或行尾错误 |
| `COMPOSE_ENV_FILES=.env.test make check` | 0 | 五包 Go 覆盖率达标，前端 12/12，报告与观测校验通过，OpenAPI 一致，26 组 API 全部通过 |
| `COMPOSE_ENV_FILES=.env.test make check-security` | 0 | SEC-05 命中 0；npm 五档计数均为 0；两个 Go 模块可达通告均为 0；SEC-01–04、SEC-07 为 GREEN |
| `COMPOSE_ENV_FILES=.env.test make check-risks` | 0 | 并发、事务、权限三项分别输出 PASS |
| `COMPOSE_ENV_FILES=.env.test python3 apitest/run_all.py --case api/delivery/GET.py` | 0 | 登录 200、提交 202、任务从 pending 到 succeeded、跨班详情 404、检索命中 0、审计匹配 |
| `make prove-gate-red` | 2（预期） | 基准退出 0；变异输出 `EXPECTED_RED frontend/tests/grading.test.mjs:30 actual=false expected=true gate_exit=2` |
| `SECURITY_PROVE_RED=1 make check-security` | 2（预期） | 隔离合成样本使扫描器退出 1，输出 `gate=RED synthetic_fixture=true scanner_exit=1` |

五包实测保持原下限：`chunking` 82/83（98.80%）、`config` 99/116（85.34%）、`observability` 78/78（100.00%）、`subjects` 12/12（100.00%）、`runtimehttp` 108/153（70.59%）。查询计划用例实际命中 `idx_grade_assignment_subject`（`ref`，24 行）与 `audit_class_time`（`range`，31 行），全表扫描为 0。

两个红灯命令执行前后的工作树指纹均为 `a584617c4a2101b2b24db1ae78a6064604b3e39b70604ea04199fdf29c98ee11`，指纹由 HEAD、工作树状态和 Git 二进制差异组成。测试副本及合成样本均已清理；正常安全门禁改写基线统计后已还原 `reports/security-baseline.md`，未产生漏洞结论变化。

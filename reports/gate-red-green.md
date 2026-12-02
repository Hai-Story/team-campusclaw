# 门禁红绿证明

2026-12-02 交接说明。本文原有记录随「张海峰-第10课交接.zip」提供，保留其原日期、环境和结论。本次复测及待完成事项汇总见[交付验证矩阵](delivery-matrix.md)。历史记录以原记录者的证据为准。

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

复核时在试验副本分别改为 203、还原 202，重跑两次相同入口并记录退出码。验证以本地源码树定位，协作提交完成后填写实际修复提交号。

同轮 `COMPOSE_ENV_FILES=.env.test make check-security` 退出 0。资产检查 SEC-05 命中 0，npm 高危和严重均为 0，Go 两个模块可达通告各 0。安全接口用例与 SEC-01、02、03、04、07 均通过。GitHub 的必需检查阻断证据在平台实际运行后单独登记。

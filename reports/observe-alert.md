# 运行观测与告警

日期：2026-11-23（北京时间）。隔离 Compose、合成任务与本地模型替身。运行镜像版本 `local-7273fe272f35`。

按 README 启用运维 profile，从运行主机打开 `http://127.0.0.1:19090/`。执行 `python3 apitest/observe_delivery.py`，结束后检查 `docker compose --env-file .env.test logs --no-log-prefix observe`。

## 面板

| 技能 | 窗内成功 | 窗内失败 | 窗内取消 | 错误率 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 解题引导 | 1 | 1 | 0 | 50% |
| 作业批改 | 3 | 0 | 0 | 0% |
| 错题讲解 | 1 | 0 | 0 | 0% |

同窗 102 个完成请求，P95 333 ms，待批改任务 0 个。Chrome 验证调用量和错误率各三条数据序列，P95 与待批改数并排；切换时间范围后告警可见。

聚合字段仅记录技能、结果、时长及队列数。教学入口和内部无凭据请求返回 404，内部查询参数非法返回 400，跨站面板读取返回 403。

## 就绪告警

每 15 秒检查就绪。连续失败三次则持久化通知并向面板 `/#alerts` 投递，负责人检查依赖和日志。正常样本将同一通知标为已恢复。

停止隔离 Qdrant 后，教学入口 /health 从 200 转为 503，/live 保持 200。三个失败样本分别在 01:18:24、01:18:39、01:18:54，第三次采样时送达站内告警。Qdrant 启动后 /health 返回 200。01:19:09，同一告警标为恢复，全程仅产生一条新通知。

测试入口退出 0。触发和恢复由 Compose 的真实依赖状态驱动。

## 2026-12-02 独立复测

macOS arm64，Docker Engine 29.8.0、Compose 5.5.1，Docker 10 CPU、8319504384 字节内存。隔离项目 `campusclaw-team-test-zhang10`，Web 18085、运维入口 19090，合成账户与本地替身，镜像版本 `zhang-l10-03-d00a1118`。

03 提交 `c178f96083616d6da896053b2b0399bf9b8563a8`，受测树 `d00a1118b8fe0d03eebcacb4f1d0e99da7b16cc3`。`docker compose --env-file .env.test --profile test --profile observe up --build -d --wait --wait-timeout 180` 退出 0，构建内 Go vet 与 Go 测试通过。`python3 -m unittest discover -s deploy/observe -q && python3 apitest/observe_delivery.py` 退出 0，单元测试 1 项通过。

三技能成功次数均为 1，讲题失败次数为 1。完成请求 11 个，P95 55 ms，待批改 0 个。教学入口内部指标 404，内部无凭据 404，非法参数 400，跨站面板请求 403。

就绪状态 200 → 503 → 200，中断期间存活 200。失败采样 Unix 秒为 `[1796221863, 1796221878, 1796221893]`，告警触发 `1796221893`，恢复 `1796221908`，仅产生一条新通知。观察器日志同时记录 firing 和 resolved。本轮未重跑浏览器视觉走查。

原始 JSON 保存在执行工作区检出目录外，SHA-256 `06ccb30249428bbb52d04ddb1893cece2a3a98813a6daf4620e7fa77f1d48972`。

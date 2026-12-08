# CampusClaw —— 中小学教研智能体功能扩展

在现有平台上增量开发，覆盖教师备课、作业批改与学生学习。

[小组仓库](https://github.com/Hai-Story/team-campusclaw) · [扩展规划](docs/project-brief.md) · [项目报告](report.md)

## 功能

- 师生角色与班级隔离，班级资料管理，关键词、向量和混合检索，引用本班资料的问答与流式会话。
- 语文、数学、英语、物理、化学、生物、政治、历史、地理九科知识点与图谱，支持讲义关联、学生收藏和教师审核。班级资料另设“其他”。
- 教师依据本班讲义备课，生成教案与命题草稿，维护私有题库和试卷。
- 发布单题与多题作业，支持题库选题和学生未读提醒。提交、任务与发件箱同事务受理，异步批改支持接管、去重和有界重试。
- 教师确认最终对错与分数。学生可查看错题讲解、开展分步讲题模拟和间隔复习，学情诊断以最新作答的教师终评为准。
- 教学技能与 MCP 工具接入。教师可按操作者、技能、结果和时间回查本班审计，关联请求标识与模型用量。

## 启动

需要 Docker Compose、Python 3、Node.js 24、npm 和 OpenSpec CLI 1.13.0。

```bash
git clone https://github.com/Hai-Story/team-campusclaw.git
cd team-campusclaw
python3 scripts/dev_env.py
# 在本机 .env 填写 CHAT_BASE_URL、CHAT_API_KEY、CHAT_MODEL
docker compose --profile test up --build -d
```

打开 <http://127.0.0.1:18080>。测试账号为班级 A 教师 `teacher_a`、学生 `student_a1` 和 `student_a2`，以及班级 B 学生 `student_b1`。口令从本机配置读取。保留与数据卷配套的凭据，模型密钥仅在服务端使用。[配置说明](docs/configuration.md)

### 初中示例

```bash
docker compose exec -T api /app/seed-junior -apply -teacher teacher_a
docker compose exec -T api /app/seed-junior -apply -homework -teacher teacher_a
```

先导入九科 54 个主题，再从题库补充 27 份示例作业。导入前备份数据库和上传资料。重复执行会跳过已完成的内容。

## 检查

### 从空目录启动隔离演示

以下命令在独立检出目录运行，使用合成账号、独立数据卷和本地模型替身，入口为 <http://127.0.0.1:18081>。

```bash
python3 scripts/dev_env.py --test
docker compose --env-file .env.test --profile test up --build -d --wait --wait-timeout 180
npm --prefix frontend ci
COMPOSE_ENV_FILES=.env.test make check
COMPOSE_ENV_FILES=.env.test make check-security
python3 apitest/run_all.py --case api/delivery/GET.py
```

同机已有演示栈时，用 `python3 scripts/dev_env.py --test --test-instance demo --test-port 18083` 初始化第二份检出。合成安全红灯使用 `SECURITY_PROVE_RED=1 make check-security`，预期退出非零。[启动复现](reports/boot-reproduce.md) · [门禁证据](reports/gate-red-green.md) · [交付验证矩阵](reports/delivery-matrix.md)

### 真实模型评测

评测使用隔离合成数据及本机配置的模型服务，会消耗相应模型额度。[分项结果](reports/learning-expansion.md)

```bash
python3 apitest/evaluate_model.py --live
python3 apitest/evaluate_lessons.py --live
python3 apitest/evaluate_extensions.py --live --feature walk
python3 apitest/evaluate_extensions.py --live --feature graph
python3 apitest/evaluate_extensions.py --live --feature bank
python3 apitest/evaluate_guidance.py --live
python3 apitest/evaluate_diagnosis.py --live
python3 apitest/evaluate_learning_tools.py --live
python3 apitest/evaluate_learning_tools.py --live --review
```

接口文档见 [Swagger](http://127.0.0.1:18080/swagger/index.html) 和 [OpenAPI 原文](backend/internal/apidocs/static/openapi.json)。`/live` 检查进程存活，`/health` 检查依赖就绪。

## 运行观测

```bash
docker compose --env-file .env.test --profile test --profile observe up --build -d --wait
```

运维面板默认地址为 <http://127.0.0.1:19090>，展示三个技能的调用量与错误率、近 5 分钟接口 P95 和待批改任务。就绪每 15 秒采样，连续三次失败发送站内告警。[观测与告警](reports/observe-alert.md) · [构建记录](reports/pipeline.md)

## 小组分工

| 姓名 | 分工 | 主要职责 |
| --- | --- | --- |
| 曾钰杰 | 制定规约 | 明确范围、失败处理和验收条件，维护 OpenSpec。 |
| 郑靖炫 | 开发系统 | 实现前后端、智能体和工具接入，维护核心链路。 |
| 张海峰 | 项目验收 | 核对功能、失败路径与权限，整理测试及演示证据。 |

## 开发流程

按 OpenSpec 的 Propose、Review、Apply、Verify、Archive 推进。每个任务运行对应检查后提交，提交注明 Change、Verify、Evidence，协作分支通过 PR 评审合并。[仓库规则](AGENTS.md) · [架构](docs/architecture.md) · [数据字典](docs/data-dictionary.md) · [异步批改规约](openspec/changes/2026-11-04-async-grading/specs/async-homework-grading/spec.md) · [主干设置](docs/lesson-07/repository-settings.md)

沿用 [MIT License](LICENSE) 及其版权声明。

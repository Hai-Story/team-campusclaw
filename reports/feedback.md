# 移动端使用反馈

截至 2026-12-02，窄屏走查使用隔离合成账号。三位真实使用者的反馈与非作者交叉评审待完成。[启动复现](boot-reproduce.md)

## 使用记录采集

在同一已核对的演示版本上，邀请三位使用者分别完成登录、合成作业提交、轮询初判、换另一个班的合成账号核对资料隔离。请每人记录一个实际场次，包括匿名场次编号、镜像版本、触发的接口、可复核状态或请求标识、观察到的结果、原来的期望和差异。材料或答题用合成内容。需要诊断的记录由负责人在审计页回查。

验收负责人为每条真实差异追加任务编号，或写明本轮不做的具体理由。决定采纳的缺陷先固化为用例，再在新版本复测并引用提交和复测结果。

## 非作者复现

验收负责人组织另一份检出目录启动、两条门禁与移动四步走查。每项变更由本项作者之外的成员独立复跑。记录运行机器及浏览器、镜像版本、命令、退出码、四步状态和审计结果。失败项进入修复列表，并由同一判据复测。

## 演示栈模拟用户走查（2026-12-08）

说明：以下记录为 2026-12-08 在本机隔离演示栈（`campusclaw-team-test-walk20261208`，`http://127.0.0.1:18085`，源码提交 `c597bb60d4e4f44f4b3dcf1193ad5961bbfe226a`，本地模型替身 `fixture-chat`）上执行的**演示栈模拟用户端到端走查**（真实接口调用、审计核查与浏览器桌面 `1280×800` 及窄屏 `375×812` 交互实测），**不冒充三位外部真实人类使用者的试用反馈**。`report.md` 中的 `真实用户反馈一`、`真实用户反馈二`、`真实用户反馈三` 仍保持 `待填`，待收集外部真实试用者记录后再补充。

### 演示环境与基线核验

- 启动命令：`python3 scripts/dev_env.py --test --test-instance walk20261208 --test-port 18085` 后执行 `docker compose --env-file .env.test --profile test up --build -d --wait --wait-timeout 180`，全栈健康就绪（`db`、`rabbitmq`、`qdrant`、`mcp-demo`、`api`、`worker`、`relay`、`web`、`gateway`）。
- 镜像与探针：
  - `api`：`sha256:401d8852ca56056949fd4c8555c86c2df0c53121caa3620d9af0385492480642`（OCI revision `c597bb60d4e4f44f4b3dcf1193ad5961bbfe226a`）
  - `web`：`sha256:d26bbd0583ae8db5d5c2c78389ab02a91558ddf3f2be07954fa3d5f83b8cafd8`（OCI revision `c597bb60d4e4f44f4b3dcf1193ad5961bbfe226a`）
  - `mcp`：`sha256:2daa4da8875bafbfb37cdc08ed2f39574380c1c28715f7a1353d2b0eacf60177`（OCI revision `c597bb60d4e4f44f4b3dcf1193ad5961bbfe226a`）
  - `/live` 返回 HTTP 200（`status=alive`）；`/health` 返回 HTTP 200（`status=ok`，`storage`/`search`/`tools` 均为 `up`）。
- 交付合约预检：`COMPOSE_ENV_FILES=.env.test python3 apitest/run_all.py --case api/delivery/GET.py` 退出 0（`PASS`）。
- 走查结束后已执行 `docker compose --env-file .env.test --profile test down -v` 并移除 `.env.test`，容器、卷与网络清理完毕。

### 路径一（W1）：学生提交与初判轮询

- **操作账号与设备**：`student_a1`（A 班学生），接口走查 + 浏览器桌面端（`1280×800`）与窄屏端（`375×812`），控制台报错 0 条（登录页未登录态 `GET /api/me` 返回预期 401 除外）。
- **接口与审计实测**：
  - `teacher_a` 创建合成数学作业 `模拟走查-一次函数求值`（`POST /api/assignments` 返回 201，`assignment_id=2`，满分 10）；`student_a1` 登录（`POST /api/login` 返回 200）。
  - 暂停 `worker` 后提交作答 `"3"`（`POST /api/assignments/2/submissions` 返回 202，耗时 `0.009s`，`submission_id=2`，`task_id=f3830e410d912a2841029af831ecb664`，`x-request-id=4d412e1d5262dd8238bb2abba36f44fa`），`GET /api/tasks/f3830e410d912a2841029af831ecb664` 为 `pending`。
  - 恢复 `worker` 后轮询观察状态依次经 `pending` → `running` → `succeeded`，AI 初判 `correct=false` 且不含 `score` 字段；`GET /api/mistakes?subject=math` 返回 200 且该作业进入错题列表。
  - `GET /api/audit-events?request_id=4d412e1d5262dd8238bb2abba36f44fa` 查得记录 `id=34`：`actor_id=2`、`action=POST /api/assignments/{id}/submissions`、`object=id:2`、`http_status=202`、`result=succeeded`。
- **浏览器界面实测**：
  - 在「提交作业」输入 `"2"` 点击「重新提交作答」，`POST /api/assignments/2/submissions` 返回 202，轮询 `GET /api/tasks/d837b86c8d393d43dba6330e46e46d65` 后界面由「当前有效判断：待判定 / 等待初判」变为「当前有效判断：正确 / AI已初判，待教师终评」。
  - `375×812` 窄屏下检查「提交作业」与「班级资料」：`html`、`body`、`main` 盒宽均为 `360px`（375px 减滚动条，文档级无横向溢出），但顶部横向导航条自身宽超视口，活动标签位于视口右侧可视范围之外。

### 路径二（W2）：教师复核终评与版本冲突

- **操作账号与场景**：`teacher_a`（A 班教师），复核 `student_a1` 提交记录与审计页面。
- **接口与审计实测**：
  - `GET /api/assignments/2/submissions` 返回 200（列表 1 条）。
  - `PUT /api/submissions/2/review` 提交终评（`correct=true`、`score=9`、`expected_version=0`）返回 200（`version=1`，`x-request-id=f954dfa12cea2c39e7cd9321dd4b45d5`）。
  - 使用过期版本 `expected_version=0` 重放同一终评接口返回 409（`终评已更新，请刷新后重试`，`x-request-id=ed5f8a54fd98bc93f1a5950de2d58092`）。
  - `student_a1` 查询 `GET /api/assignments/2/my-submission` 返回 200，同时保留 `result.correct=false` 与 `final_review`（`correct=true`、`score=9`、`version=1`）；随后 `GET /api/mistakes?subject=math` 返回 200 且该题已移出错题列表。
  - `GET /api/audit-events?request_id=f954dfa12cea2c39e7cd9321dd4b45d5` 查得记录 `id=51`（`actor_id=1`、`action=PUT /api/submissions/{id}/review`、`object=id:2`、`http_status=200`、`result=succeeded`）；过期冲突请求查得记录 `id=52`（`http_status=409`、`result=failed`）。
- **浏览器界面实测**：
  - 在「作业发布与批改」选中 `模拟走查-一次函数求值` 后点击右上角「批改作业」，同时显示 `student_a1` 的最新作答（`2`，AI 初判正确，待教师终评）与历史作答（`3`，`9 / 10 分 · 正确`，`终评版本 1`）。
  - 在「审计记录」页看到 90 条卡片（每页 20 条，含分页与操作人 ID、技能标识、时间范围、处理结果筛选）。

### 路径三（W3）：B 班跨班越权与检索隔离

- **操作账号与场景**：`student_b1`（B 班学生），跨班读取 A 班合成资料（`material_id=4`，含唯一词 `walkcheck20261208`）、A 班作答任务及检索。
- **接口与审计实测**：
  - 基准对照：`student_a1` 调用 `GET /api/materials/4` 返回 200，`POST /api/search` 检索 `walkcheck20261208` 返回 200（1 条命中）；`student_b1` 登录返回 200。
  - 跨班单资源同形 404：`student_b1` 调用 `GET /api/materials/4`（`x-request-id=2c5a879df9e61aa9bd93575008ff8e9f`）与 `GET /api/materials/9223372036854775807`（`x-request-id=dfa1ac4a3be6fd97d8f3fadd0bba5373`）均返回 404，去除追踪字段后响应体完全一致（`{"error": "材料不存在"}`）。
  - 其他跨班与越权访问：`student_b1` 访问 `GET /api/tasks/f3830e410d912a2841029af831ecb664` 返回 404、`GET /api/assignments/2/my-submission` 返回 404、`PUT /api/submissions/2/review` 返回 403；`POST /api/search` 检索 `walkcheck20261208`（`x-request-id=c39812f8de7053f05f3b0b6e8ef76262`）返回 200 且命中数为 `0`。
  - 审计范围隔离：A 班教师查询上述 `student_b1` 请求标识返回 `total=0`。
- **浏览器界面实测**：
  - `student_b1` 进入「班级资料」仅见 `本班资料 1`（`B 班种子讲义：教研材料示例`），未出现 A 班资料；在「知识问答」与「知识检索」输入 `walkcheck20261208` 均未命中或泄露任何 A 班内容。

### 交互问题与处置清单

| 编号 | 观察位置 | 问题描述与改进建议 | 本轮处置与说明 |
| --- | --- | --- | --- |
| U-01 | `375×812` 顶部导航条 | 窄屏横向导航未自动把当前激活标签滚动到可视区（如「提交作业」「班级资料」初始落在屏幕右侧外，部分条目在边缘被截断） | 记入后续界面优化项（补充激活项自动 `scrollIntoView` 或折叠抽屉菜单）；本轮不改前端源码，遵循 `2026-12-02-final-delivery-polish` Non-goals |
| U-02 | `1280×800` 桌面侧边栏 | 在 `800px` 视口高度下，底部账号信息与「登出」按钮被折叠在首屏下方需滚动可见；带角标的「提交作业」和「作业发布与批改」会折成两行 | 记入后续界面优化项（精简侧边栏间距与标签折行）；本轮不改前端源码 |
| U-03 | 「班级资料」学科列表 | 学科筛选区使用 3 行内嵌滚动框且按固定学科顺序把数量为 0 的学科排在前面，导致有资料的「其他」分类被折叠在滚动区域下方 | 记入后续界面优化项（有资料学科前置或展开显示）；本轮不改前端源码 |
| U-04 | 「作业发布与批改」操作入口 | 选中作业后提示「点击“批改作业”查看学生提交并确认终评」，但「批改作业」按钮位于页面右上角横幅而非选中作业卡片内 | 记入后续界面优化项（在选中作业详情区增加直达按钮）；本轮不改前端源码 |
| U-05 | 「审计记录」筛选与展示 | 「查询记录」按钮缺少明显按钮底色/边框；「操作人」仅显示和按数字 ID 筛选；长路径会单词内折行；只读 `GET` 请求与业务变更混排且缺少仅看变更/技能调用的快捷筛选 | 记入后续界面优化项（优化按钮样式、路径断行及事件类型筛选）；本轮不改前端源码 |
| U-06 | 「知识问答」未命中兜底提示 | 搜索无关唯一词 `walkcheck20261208` 时虽未泄露外班资料，但「知识问答」仍挂出本班种子讲义引用 `[1]` 并给出通用回答，易让用户误以为命中关键词 | 记入后续体验优化项（区分关键词无命中提示与向量低分兜底）；本轮不改逻辑，安全隔离已确认有效 |
| U-07 | 页面地标结构 | 部分视图在最外层 `<main>` 内嵌套了第二层 `<main>`，严格无障碍地标查询会命中两个 `<main>` | 记入后续可访问性优化项（内层改用 `<section>`）；本轮不改前端源码 |

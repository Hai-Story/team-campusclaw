# 启动复现与移动端走查

日期：2026-11-23。本机 macOS arm64、Docker Compose 5.5.1。另建源码目录和空数据卷，使用合成账号与本地模型替身。

受测源码树 `75336a6914864f6e4b70ffd86b214d493db7e16e`，镜像版本 `local-75336a691486`。

## 启动

```bash
python3 scripts/dev_env.py --test --test-instance lesson10 --test-port 18083
docker compose --env-file .env.test --profile test up --build -d --wait --wait-timeout 180
docker compose --env-file .env.test --profile test ps
curl --fail http://127.0.0.1:18083/health
curl --fail http://127.0.0.1:18083/live
```

启动退出 0。Web、API、MySQL、RabbitMQ、Qdrant、MCP 健康；中继、消费者与网关替身运行。两个探针返回 200，`/health` 的 storage、search、tools 均为 up。用户工作区与批改入口可访问。

| 镜像 | 实际镜像 ID | OCI revision |
| --- | --- | --- |
| api | `sha256:48429955720c953636bfab6d8648d898a56b2c035cd6abe1d1896b4e2e68bf86` | `local-75336a691486` |
| web | `sha256:1c51cb0b90c2c8cdfc740b012d90aa851c7ed85112fc4109b1bd46a9bcc93593` | `local-75336a691486` |
| mcp | `sha256:fdc83ea65c71e6c5bc90a97ce1d5214e3b4d15a0b76292e63f57d20cf291c99a` | `local-75336a691486` |

检查运行层文件，API 只有二进制与运行目录，Web 只有浏览器资产及 Nginx 运行文件，两者均无 `/src`、本机环境文件、Go 编译器或 Node 构建环境。完整资产与运行日志扫描另见[门禁红绿](gate-red-green.md)。

## 移动端

`python3 apitest/run_all.py --case api/delivery/GET.py` 退出 0。另在 Chrome 的 375 × 812 触摸视口使用页面实测，文档宽 375 px。

| 操作 | 实际结果 |
| --- | --- |
| A 班学生登录 | 200，进入学生工作台 |
| 提交该班合成作业 | 202，返回有效任务标识 |
| 启用批改消费者、等轮询 | pending → running → succeeded，页面显示初判 |
| B 班查 A 班材料详情 | 与不存在同形 404；回归另核对通用检索 200、零命中 |
| 本班教师查提交事件 | 请求标识对应 202，操作、时间、身份、对象、结果及技能模型元数据字段齐备 |

验证使用同源 Web 入口。截至 2026-12-02，实体设备和非作者复现仍待补证。[反馈记录](feedback.md) · [就绪和告警实测](observe-alert.md)

## 2026-12-08 异机空目录启动与健康检查复测

日期：2026-12-08。环境：全新纯 ASCII 临时检出、独立空数据卷，macOS 26.6、Apple M5、arm64，Docker 29.7.2、Docker Compose 5.5.1、Node 24.23.0。受测基线：最新 `main` 提交 `bf7abac3c24d886e76f637062b1919e64878c8f2`，已确认其包含指定合入祖先 `511b23b2a1f916bed9f9410c5a5a6956796c6d29`。隔离实例为 `zheng-recheck`，Web 端口 `18186`，使用合成账号、本地模型替身和独立 Compose 项目。

手段：从空目录 `git clone` 后基于 `origin/main` 建验证分支，依次安装前端依赖、生成隔离配置、构建并等待全部服务健康，再请求存活与就绪探针。

```bash
npm --prefix frontend ci
python3 scripts/dev_env.py --test --test-instance zheng-recheck --test-port 18186
COMPOSE_ENV_FILES=.env.test docker compose --env-file .env.test --profile test up --build -d --wait --wait-timeout 180
curl -sS http://127.0.0.1:18186/live
curl -sS http://127.0.0.1:18186/health
```

实际退出：`npm ci`、配置生成和 Compose 启动均为 0；`/live` 与 `/health` 均返回 HTTP 200。应用、Web、MCP、MySQL、RabbitMQ、Qdrant、中继、消费者和网关替身全部健康，镜像 OCI revision 均为受测提交。`/live` 返回 `status=alive`，`/health` 返回 `status=ok`，`storage`、`search`、`tools` 均为 `up`。

初次检出目录包含非 ASCII 字符时，前端注入渲染测试把路径编码后交给 esbuild，构建未能解析该路径并使 `make check` 提前退出；Node 26.8.2 与仓库要求的 Node 24.23.0 均可复现。未修改业务代码、测试或阈值。将同一份全新克隆迁到纯 ASCII 临时路径后，删除测试卷并从空数据卷重新启动，上述启动与探针再次通过，后续完整门禁在该环境执行。

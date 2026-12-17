# Wenshu · NL2SQL 数据问答工作台

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white&style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white&style=flat-square)
![LangGraph](https://img.shields.io/badge/LangGraph-13%20nodes-1C3C3C?style=flat-square)
![Qdrant](https://img.shields.io/badge/Qdrant-vector%20recall-FF4088?style=flat-square)
![Elasticsearch](https://img.shields.io/badge/Elasticsearch-8.x-005571?logo=elasticsearch&logoColor=white&style=flat-square)
![Vue](https://img.shields.io/badge/Vue-3.5-42B883?logo=vue.js&logoColor=white&style=flat-square)
![TypeScript](https://img.shields.io/badge/TypeScript-strict-3178C6?logo=typescript&logoColor=white&style=flat-square)

> **把“自然语言 → SQL”做成一条可召回、可校验、可回环、有边界的 Agent 流水线，而不是一句 prompt 直接丢给大模型。**

用户用中文提问，系统依次完成：理解问题 → 关键词提取 → 三路并行召回 → 候选过滤 → 补充上下文 → 生成 SQL → `EXPLAIN` 校验 → 失败自动修正 → 执行，最后通过 SSE 把每一步的状态和结果流式推给 Vue 工作台。

---

## 目录

- [为什么不是 Prompt-to-SQL](#为什么不是-prompt-to-sql)
- [系统架构](#系统架构)
- [核心链路：13 个 LangGraph 节点](#核心链路13-个-langgraph-节点)
- [五个工程亮点](#五个工程亮点)
- [关键设计决策](#关键设计决策)
- [快速开始](#快速开始)
- [目录结构](#目录结构)
- [边界与限制](#边界与限制)
- [Roadmap](#roadmap)

---

## 为什么不是 Prompt-to-SQL

把数据库 schema 拼进 prompt、让大模型直接输出 SQL，能跑通 demo，但落在真实数仓上会遇到五个问题。本项目针对每个问题都有对应设计：

| 现实问题 | 直接 Prompt 方案的后果 | 本项目的处理 |
|---|---|---|
| 业务表多、字段多，塞不进上下文 | 漏表、漏字段、编造列名 | **检索增强**：先向量召回候选列/指标，再由 LLM 过滤，控制进入 prompt 的语义范围 |
| 业务黑话、字段别名多 | 用户说的“客单价”对不上 `AOV` | **语义层**：元数据库维护字段描述、别名、指标口径，作为召回的语义基础 |
| 枚举值（省份、品类、品牌）需要精确匹配 | LIKE 模糊匹配、漏数据 | **ES 全文召回**：把真实枚举值建索引，问题中的值先召回再拼进上下文 |
| LLM 生成的 SQL 不保证可执行 | 一次报错就失败 | **校验回环**：`EXPLAIN` 校验 → 失败进入修正节点 → 回到校验，直到通过或达到递归上限 |
| “把所有订单导出来”这类请求 | 直接把全量明细返回给用户 | **意图闸门**：意图节点拦截越界/全量请求，不执行查询，引导用户改为聚合分析 |

---

## 系统架构

```mermaid
flowchart LR
    U["用户问题"] --> API["FastAPI<br/>POST /agent/query"]
    API --> G{{"LangGraph 状态机"}}

    G --> QI["① 意图判定"]
    QI -->|通过| KW["② jieba 关键词"]
    QI -->|拦截| CLR["澄清提示 · 结束"]

    KW --> QC["③ Qdrant 列召回"]
    KW --> QM["④ Qdrant 指标召回"]
    KW --> ES["⑤ ES 枚举值召回"]

    QC --> MG["⑥ 合并候选"]
    QM --> MG
    ES --> MG

    MG --> FT["⑦ 过滤表"]
    MG --> FM["⑧ 过滤指标"]

    FT --> CTX["⑨ 补充数据库上下文"]
    FM --> CTX

    CTX --> GEN["⑩ 生成 SQL"]
    GEN --> VAL["⑪ EXPLAIN 校验"]
    VAL -->|失败| COR["⑫ 修正 SQL"]
    COR --> VAL
    VAL -->|通过| EXE["⑬ 执行 SQL"]

    EXE --> OUT["SSE StepSchema<br/>节点状态 + 结果"]
    OUT --> UI["Vue 工作台<br/>时间线 + 结果表"]

    QC -.-> QD[("Qdrant<br/>列 / 指标向量")]
    QM -.-> QD
    ES -.-> ESIDX[("Elasticsearch<br/>value_info")]
    CTX -.-> META[("元数据库 MySQL<br/>表 · 字段 · 指标 · 别名")]
    CTX -.-> DW[("业务数仓 DW<br/>只读")]
```

**四类依赖，职责分离：**

| 组件 | 作用 | 关键约束 |
|---|---|---|
| MySQL 元数据库 | 存放表、字段、指标、别名、示例值等语义信息 | 由 `meta_config.json` 白名单驱动，离线构建 |
| MySQL 业务数仓 | 真实订单数据 | 只读，系统不修改业务库结构 |
| Qdrant | 列信息、指标信息的向量索引 | 支持列 / 指标两个维度的语义召回 |
| Elasticsearch | 枚举值全文索引 | 解决省份、品类、品牌等值的精确匹配 |

---

## 核心链路：13 个 LangGraph 节点

节点定义见 [`backend/agent/graph.py`](backend/agent/graph.py)，每个节点通过 `runtime.stream_writer` 推送统一事件。

| # | 节点 | 职责 | 拓扑角色 |
|---|---|---|---|
| ① | `query_intentions` | 判断问题是否属于可处理范围，拦截全量明细请求 | 条件边：通过 / 结束 |
| ② | `keywords_injest` | jieba 提取关键词 | 并行分发起点 |
| ③ | `qdrant_columns_search` | 向量召回相关字段 | 并行分支 |
| ④ | `qdrant_metrics_search` | 向量召回相关指标 | 并行分支 |
| ⑤ | `es_fultext_search` | 全文召回枚举值 | 并行分支 |
| ⑥ | `merge_infos` | 把三路召回组装成“表 → 字段”候选结构 | 扇入（等待全部完成） |
| ⑦ | `filter_tables` | LLM 过滤无关表 | 并行分支 |
| ⑧ | `filter_metrics` | LLM 过滤无关指标 | 并行分支 |
| ⑨ | `add_extra_context` | 注入数据库版本、方言、日期等上下文 | 扇入 |
| ⑩ | `generate_sql` | 基于筛选后的语义信息生成 SQL | LLM 节点 |
| ⑪ | `validate_sql` | 用 `EXPLAIN` 校验 SQL 可执行性 | 条件边 |
| ⑫ | `correct_sql` | 根据 EXPLAIN 报错修正 SQL，再回到校验 | 回环 |
| ⑬ | `execute_sql` | 执行 SQL，`flush=true` 推送最终结果 | 终止节点 |

这一链路把“生成 SQL”拆成 **召回 → 收敛 → 生成 → 自检** 四个阶段，每个阶段都可以独立观察、替换和评估。

---

## 五个工程亮点

### 1. 三路混合召回：向量语义 + 全文精确值

`keywords_injest` 之后，LangGraph 同时扇出三条边：Qdrant 列召回、Qdrant 指标召回、ES 枚举值召回。三条分支全部完成后才进入 `merge_infos`。

- **为什么并行**：三路互不依赖，扇出能显著缩短首字延迟；
- **为什么混合**：向量擅长“语义相近”，ES 擅长“值精确匹配”，两者互补；
- **语义从哪来**：[`backend/conf/meta_config.json`](backend/conf/meta_config.json) 为每张表、每个字段声明 `role`、`description`、`alias`、`sync`，[`backend/scripts/init_data.py`](backend/scripts/init_data.py) 据此读取业务库的类型/示例值，写入元数据库、Qdrant 和 ES。

### 2. 意图闸门：先判断“该不该查”，再决定“怎么查”

[`backend/agent/nodes/query_intention.py`](backend/agent/nodes/query_intention.py) 调用 LLM 并强制输出 Pydantic 结构：

```python
class QueryOutPut(BaseModel):
    should_continue: bool
    suggestions: list = []
```

提示词见 [`backend/agent/prompts/query_intention.md`](backend/agent/prompts/query_intention.md)，明确拦截：

- 与数据模型无关的闲聊、写作、编程类问题；
- “导出全部订单”“列出所有明细”等全量数据请求；
- 无法映射到现有表/字段/指标的问题。

拦截后图直接走到 `END`，**不检索、不生成、不执行 SQL**，前端展示澄清卡片与示例问题。这把“模型能不能答”提前变成了“系统该不该答”。

### 3. SQL 自校正回环：用数据库自己验证 SQL

传统流程是“生成一次、失败即止”。本项目把校验和修正拆成两个节点：

```text
generate_sql → validate_sql ──失败──→ correct_sql
                    ↑                    │
                    └────────────────────┘
                    └──通过──→ execute_sql
```

[`backend/agent/nodes/validate_sql.py`](backend/agent/nodes/validate_sql.py) 通过 `EXPLAIN` 检查语法与可执行性，[`backend/repo/mysql.py`](backend/repo/mysql.py) 的 `validate_sql` 只做校验、不返回数据；失败时把数据库报错作为修正输入交给 `correct_sql`。图配置 `recursion_limit=20` 防止无限回环。

### 4. SQL 安全边界：能查 ≠ 能看

系统在多个层次收紧了 SQL 的可见范围：

- **数据库层**：业务数仓只读，初始化脚本只读取 schema 与示例值；
- **接口层**：`StepSchema` 不携带 `sql_info`，最终结果只通过 `flush=true + data` 返回；
- **展示层**：前端 [`frontend/src/constants/nodes.ts`](frontend/src/constants/nodes.ts) 维护 `SQL_NODES` 与 `RAW_ERROR_NODES` 白名单，SQL/数据库/检索节点的错误只显示通用文案，原始错误仅写 `console`；
- **产品层**：界面任何位置不得展示 SQL 语句。

这不是“SQL 完全不外流”的绝对安全，而是**展示级脱敏 + 意图级拦截 + 只读数据源**的组合边界，后续可进一步升级为 AST 校验与行级权限（见 Roadmap）。

### 5. SSE 可观测链路 + 前端状态归约

- 后端每个节点用 `StepSchema` 推送 `node / status / error / flush / data`，[`backend/api/agent_router.py`](backend/api/agent_router.py) 以 `text/event-stream` 返回；
- 前端因为 `EventSource` 只支持 GET，改用 `fetch + ReadableStream` 手写 SSE 分帧，处理多字节中文分块、EOF 无 `[DONE]` 等细节（[`frontend/src/api/agent.ts`](frontend/src/api/agent.ts)）；
- 并行节点的到达顺序不稳定，前端按固定节点顺序渲染时间线，并用纯函数归约出“进行中 / 已完成 / 失败 / 澄清 / 结果”终态（[`frontend/src/utils/turnDerive.ts`](frontend/src/utils/turnDerive.ts)）；
- 结果表客户端分页（20 行/页）+ CSV 导出（UTF-8 BOM），不把大结果集塞进 DOM。

---

## 关键设计决策

| 问题 | 选择 | 取舍与收益 |
|---|---|---|
| 业务库不可修改 | 元数据库作为语义层，`meta_config.json` 做白名单 | 零侵入业务库；只索引需要的表，控制召回范围 |
| 表/字段太多，prompt 放不下 | 先召回、再 LLM 过滤的两阶段收敛 | 降低上下文成本；过滤错误可独立排查 |
| 枚举值需要精确匹配 | Elasticsearch 全文索引 | 相比向量召回，值匹配更可靠 |
| SQL 一次生成不可靠 | `EXPLAIN` 校验 + 自动修正回环 | 提升执行成功率；用数据库反馈替代模型自省 |
| 全量明细请求 | LLM 意图闸门，直接结束流程 | 从入口阻断数据泄露与无效查询 |
| 前端不应接触 SQL | 事件契约不含 SQL；错误按节点白名单脱敏 | 降低泄露面；错误信息不污染 UI |
| 并行召回的状态合并 | LangGraph 扇出/扇入 + Pydantic 状态 | 结构清晰；新增召回源只需增加一条边 |
| 单页工作台 | 无路由、无登录、无会话持久化 | 聚焦核心链路；每次提问独立处理 |

---

## 快速开始

### 1. 启动依赖服务

```bash
cd backend/docker
# 本地创建 .env（已被 .gitignore 排除），至少配置：
#   DB_ROOT_PWD=...
#   DB_USER=...
#   DB_PWD=...
docker compose up -d mysql elasticsearch kibana qdrant
```

`docker/mysql/*.sql` 会在容器首次初始化时创建 `meta` / `dw` 两个数据库及示例数据。

可选的本地 embedding 服务（需要先下载 `bge-large-zh-v1.5` 权重到 `backend/docker/embedding/`）：

```bash
docker compose up -d embedding   # http://localhost:8081
```

### 2. 启动后端

在 `backend/` 目录：

```bash
export DB_HOST=127.0.0.1
export DB_PORT=3307
export DB_USER=root         # 与 backend/docker/.env 保持一致
export DB_PWD=...
export LLM_API_KEY=...      # 兼容 OpenAI 协议的模型服务

uv sync
uv run python scripts/init_data.py   # 构建元数据库、Qdrant、ES 索引
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

> 模型与 embedding 均可替换：当前默认使用 DashScope 的 `qwen3.7-flash` 与
> `qwen3.7-text-embedding-flash`；将 `conf/app_config.yaml` 中 `embedding.enable`
> 设为 `true` 后可切换到本地 TEI embedding 服务。

### 3. 启动前端

在 `frontend/` 目录：

```bash
npm install
npm run dev      # http://localhost:5173
npm run test     # Vitest：SSE 分帧、事件归约、CSV 等纯函数单测
npm run build    # vue-tsc 类型检查 + 生产构建
```

开发期由 `vite.config.ts` 将 `/api` 代理到 `http://127.0.0.1:8000`。

### 4. 可以试试的问题

```text
各省份的 GMV 是多少？
按会员等级统计客单价
各商品品类的销量占比是多少？
按季度统计销售额趋势
```

反例（应被意图节点拦截，不执行查询）：

```text
帮我把所有订单信息导出来
```

---

## 目录结构

```text
.
├── backend/
│   ├── api/            # HTTP 路由与请求/响应协议
│   ├── agent/          # LangGraph 图、状态、节点与提示词
│   │   ├── nodes/      # 13 个节点实现
│   │   └── prompts/    # 结构化提示词
│   ├── repo/           # MySQL / Qdrant / ES 数据访问
│   ├── clients/        # 连接客户端（异步）
│   ├── dtos/           # 层间数据模型
│   ├── models/         # SQLAlchemy ORM
│   ├── schema/         # 元数据 JSON 的 Pydantic Schema
│   ├── conf/           # 配置与 meta_config.json 白名单
│   ├── scripts/        # 离线索引初始化脚本
│   └── docker/         # MySQL / ES / Qdrant / TEI 编排
├── frontend/
│   ├── src/api/        # fetch + 手写 SSE 解析
│   ├── src/composables/# 运行状态机
│   ├── src/stores/     # Pinia 会话状态
│   └── src/components/ # 时间线、结果表、澄清卡、输入框
├── docs/plans/         # 设计与实施文档
└── CLAUDE.md           # 项目约定
```

---

## 边界与限制

明确写出边界，避免把系统能力说过头：

- **意图闸门是 prompt 级约束**，不是权限系统；极端问题仍可能误判；
- **SQL 安全目前是展示层脱敏 + 只读业务库**，尚未实现 SQL AST 白名单、行级/列级权限；
- **面向 MySQL 方言和当前零售示例数仓**，更换业务库需要重新配置语义层；
- **无多轮对话改写**，每次提问独立处理；无登录、无会话持久化；
- **索引为离线构建**，业务表结构或枚举值变更后需重跑 `scripts/init_data.py`。

---

## Roadmap

以下方向尚未实现，仅作为后续演进计划：

- [ ] 建立 Text2SQL 评估集：召回命中率、执行准确率、意图拦截准确率；
- [ ] SQL AST 安全护栏：只允许 SELECT/聚合、表级白名单、行级权限；
- [ ] 多轮上下文改写，支持“那换个地区呢”这类追问；
- [ ] 召回结果缓存与检索服务降级策略；
- [ ] 本地 embedding 权重的一键分发与 CI 构建。

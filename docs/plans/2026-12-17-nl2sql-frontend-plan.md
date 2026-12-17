# NL2SQL 对话式工作台 —— 实施计划

> 状态：**已实施（2026-12-17）**；后端零改动，澄清走 §8.5 兜底。
> 已确认：前端使用 **Vue 3 + TypeScript**；UI 组件库为 **Element Plus**；页面形态为**对话式工作台**；
> 前端只接收**最终查询结果**，**不接收、不展示 SQL 语句**；
> 用户请求“获取所有数据 / 全量明细”时，不直接返回结果，先提示用户补充更具体的问题。
> 项目长期规则见 `CLAUDE.md`，本文只记录本次前端建设的详细方案。

---

## 1. 项目目标

在现有 `backend/`（FastAPI + LangGraph）同级新增 `frontend/`（Vue 3 + TS + Vite），
形成“自然语言提问 → 后端多节点检索/生成/校验/执行 → 流式返回过程状态 → 最终以表格展示结果”的对话式工作台。

### 核心体验

1. 用户输入自然语言问题。
2. 前端立即展示用户消息，并向后端发起流式请求。
3. 前端实时显示后端执行阶段（理解问题、召回字段、召回指标、生成查询、执行查询等）。
4. 最终结果以动态列表格展示，可导出 CSV。
5. **若问题范围过大（例如“把所有订单数据都给我”“导出全部数据”）或超出数据范围，后端不执行查询、不返回数据**；
   前端展示“需要补充信息”的澄清卡片，引导用户补充指标 / 维度 / 时间范围 / 筛选条件或换一个问题。
6. 不向前端暴露 SQL 文本，界面上也不出现 SQL 语句。

### 非目标（本期不做）

- 不做 SQL 预览、SQL 编辑器、SQL 复制/导出。
- 不做登录、权限、多租户。
- 不做会话持久化（刷新页面即清空；历史仅保存在当前页面内存中）。
- 不做多页面/路由；只做单页工作台。
- 不新增查询接口（沿用现有 `POST /agent/query`）。
- 不改动 LangGraph 节点流程与检索逻辑，只补充少量的“澄清事件”字段（见 §6）。

### 反目标（做了就算失败）

- 前端自行用关键词规则判断“是否全量数据”（判定必须由后端 LLM 意图节点负责，前端只呈现结果）。
- 全量请求被后端放行并执行 `SELECT *` 或在界面上展示海量明细。
- SQL 文本以任何形式出现在 UI（包括原始错误信息里夹带的 SQL 片段）。
- 一次提问未结束时允许并发发起第二次请求。

---

## 2. 现状调研（backend 关键事实）

| 项 | 现状 |
|---|---|
| 框架 | FastAPI（`backend/main.py`），CORS 已 `allow_origins=["*"]` |
| 路由 | `POST /agent/query`，入参 `ApiSqlSchema{query: string}` |
| 响应 | `StreamingResponse`，`text/event-stream`；仅 `data: {json}\n\n` 帧 |
| 事件结构 | `StepSchema{node, status: running/success/failed, error, flush, data}` |
| 最终结果 | `execute_sql` 节点 `flush=true`，`data=list[dict]` |
| 并行节点 | `qdrant_columns_search`、`qdrant_metrics_search`、`es_fultext_search` 三路并行 |
| 重试环 | `validate_sql` 失败 → `correct_sql` → `validate_sql` |
| 意图节点 | `query_intentions` 已内置“全量明细不回答”的判定，并生成 `guide_questions`，**但当前没有推送给前端** |
| SQL 文本 | `generate_sql` 只写入 state，**目前本来就不向前端发送**（与用户要求一致） |

前端侧的关键约束：

- 浏览器原生 `EventSource` 只能 GET，本接口是 POST，因此必须用 `fetch` + `ReadableStream` 手动解析 SSE。
- 后端流结束时**不会发送 `[DONE]`**，前端以流 EOF 作为结束信号。
- 三路并行节点事件到达顺序不固定，时间线不能按事件到达顺序直接追加，必须按固定节点顺序渲染。
- `validate_sql` 可能因重试环出现多次事件，同名字段需“更新”而不是“追加”。

---

## 3. 总体架构

```
wenshu1207/
├── backend/                     # 已有，本期不改（§6 存档，暂缓实施）
│   ├── api/agent_router.py      # 不变（SSE 接口）
│   ├── agent/schema.py          # 本期不动（未来可选：+ guide_questions / reason）
│   ├── agent/nodes/query_intention.py   # 本期不动（未来可选：推送澄清信息）
│   └── agent/prompts/query_intention.md # 本期不动（未来可选：区分 too_broad / out_of_scope）
├── frontend/                    # 新增
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig*.json
│   ├── .env.development
│   └── src/ ...
├── docs/plans/                  # 本文档所在位置
└── docker/                      # 已有
```

### 请求链路

```
[Vue 输入框]
   │  POST /api/agent/query  {query}
   ▼
[Vite dev proxy] ──► [FastAPI /agent/query]
                          │
                          ▼
                   [LangGraph 流式节点]
                          │  data: {StepSchema}
                          ▼
[fetch ReadableStream 解析] → Pinia 会话状态 → 消息卡片
```

### 数据流规则

- `status=running`：该步骤转圈。
- `status=success` 且 `flush=false`：该步骤打勾。
- `status=failed`：该步骤标红；对 SQL 相关节点只显示通用文案（见 §8.4）。
- `flush=true` 且 `data` 为数组：这是最终结果，渲染表格。
- `reason` 非空 + `guide_questions` 非空：这是澄清事件，渲染澄清卡片，不渲染结果。
- 流 EOF 且既无结果也无澄清：进入错误/兜底逻辑（见 §8.5）。

---

## 4. 核心交互与状态机

### 4.1 页面结构（单页）

```
┌─────────────────────────────────────────────────────────┐
│ 头部：项目名 · 后端连接状态                              │
├─────────────────────────────────────────────────────────┤
│ 消息区（可滚动）                                         │
│  ┌ 用户消息 ────────────────────────────────────────┐   │
│  │ 各省份的 GMV 是多少？                           │   │
│  └─────────────────────────────────────────────────┘   │
│  ┌ 助手消息 ────────────────────────────────────────┐   │
│  │ 执行过程 ▾                                        │   │
│  │  ✓ 理解问题   ✓ 提取关键词   ✓ 召回字段 …        │   │
│  │  ─────────────────────────────────────────────    │   │
│  │  结果（12 行）                    [导出 CSV]      │   │
│  │  ┌──────────┬──────────┐                          │   │
│  │  │ region   │ gmv      │                          │   │
│  │  ├──────────┼──────────┤                          │   │
│  │  │ 华东     │ 123456   │                          │   │
│  │  └──────────┴──────────┘                          │   │
│  └─────────────────────────────────────────────────┘   │
│  ┌ 澄清卡片（当意图判定为 too_broad）──────────────┐   │
│  │ ⚠ 这个问题需要返回全量数据，系统只支持聚合分析。│   │
│  │   请补充统计指标、分析维度、时间范围或筛选条件。 │   │
│  │   [按地区统计 GMV] [按品类统计销量占比] …       │   │
│  └─────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────┤
│ 输入框：Enter 发送 · Shift+Enter 换行     [停止] [发送] │
└─────────────────────────────────────────────────────────┘
```

### 4.2 前端状态机

```
IDLE ──send──► STREAMING ──result──► DONE
                     │
                     ├──clarify──► CLARIFY（输入框可继续输入）
                     ├──error────► ERROR
                     └──abort────► ABORTED（保留已收到的步骤）
```

规则：

- 同一时间**只允许一个** `STREAMING`。
- `STREAMING` 时发送按钮禁用，“停止”按钮可用。
- `CLARIFY / DONE / ERROR / ABORTED` 后输入框恢复可用。
- 澄清后用户提交的新问题作为**新一轮独立请求**发送（不合并旧问题；建议问题本身是完整问题）。
- 原问题与澄清卡片保留在聊天记录中，便于对照。

### 4.3 澄清文案

后端新增 `reason` 后，前端按两种原因展示：

| reason | 标题 | 说明 |
|---|---|---|
| `too_broad` | 需要更具体的问题 | “这个问题会返回全量数据。系统只支持聚合分析，请补充统计指标、分析维度、时间范围或筛选条件中的至少一项。” |
| `out_of_scope` | 超出当前数据范围 | “这个问题不在当前业务数据的分析范围内。可以试试下面这些问题：” |

若后端尚未返回 `reason`（**本期后端不改，统一走此分支**），前端使用通用兜底文案：

> “暂时无法直接给出结果。请补充统计指标、分析维度、时间范围或筛选条件，或换一个分析类问题，例如：各省份的 GMV 是多少？”

兜底分支下，澄清卡片同样展示下方默认示例问题 chips（后端 `suggestions` 拿不到，不影响使用）。

示例问题 chips（默认值，可配置）：

- 各省份的 GMV 是多少？
- 按会员等级统计客单价
- 各商品品类的销量占比是多少？
- 按季度统计销售额趋势

**交互细节**：点击建议 chip 时，将其填入输入框并聚焦，由用户确认后发送（不直接自动发送，避免误触）。

---

## 5. 接口契约

### 5.1 请求

```http
POST /agent/query
Content-Type: application/json

{ "query": "各省份的 GMV 是多少？" }
```

### 5.2 响应（SSE）

`Content-Type: text/event-stream`，每个事件一行 `data:`，事件之间空行分隔。

### 5.3 事件类型（前端按字段推断，不要求后端新增事件类型字段）

```ts
export type StepStatus = 'running' | 'success' | 'failed'
export type ClarifyReason = 'too_broad' | 'out_of_scope'

export interface StepEvent {
  node: string
  status: StepStatus
  error: string | null
  flush: boolean
  data: Record<string, unknown>[] | null
  // ↓ 可选字段：后端本期不发送；前端按字段缺失防御，后续后端实施后自动启用
  guide_questions?: string[] | null
  reason?: ClarifyReason | null
}
```

推断规则：

```ts
const isResult = (e: StepEvent) => e.flush && Array.isArray(e.data)
const isClarify = (e: StepEvent) =>
  !isResult(e) && (e.reason != null || (e.guide_questions?.length ?? 0) > 0)
```

> 本期后端不发送 `reason` / `guide_questions`，因此 `isClarify` 恒为 false；
> 澄清由“流结束且最后事件为 `query_intentions.success`”兜底识别（§8.5 第 3 条）。

示例：

```jsonc
// 普通步骤
data: {"node":"qdrant_columns_search","status":"success","error":null,"flush":false,"data":null,"guide_questions":null,"reason":null}

// 澄清（流随后结束）
data: {"node":"query_intentions","status":"success","error":null,"flush":false,"data":null,"guide_questions":["按地区统计 GMV","按品类统计销量占比","按会员等级统计客单价"],"reason":"too_broad"}

// 最终结果（流随后结束）
data: {"node":"execute_sql","status":"success","error":null,"flush":true,"data":[{"region_name":"华东","gmv":"123456"}],"guide_questions":null,"reason":null}
```

**约束：不增加 `sql_info` 字段，不向前端发送任何 SQL 文本。**

---

## 6. 后端最小改造清单（本期不实施，仅存档）

> **决策（2026-12-17）**：用户确认本期不改后端。前端按 §8.5 兜底方案运行，
> 无法区分 `too_broad` 与 `out_of_scope`。本节保留为后续可选增强；
> 后端一旦实施，前端无需改动即可使用 `guide_questions` / `reason`。

### 6.1 `backend/agent/schema.py`

扩展 `StepSchema`：

```python
class StepSchema(BaseModel):
    node: str
    status: Literal["success", "failed", "running"]
    error: Optional[str] = None
    flush: bool = False
    data: list[dict[str, Any]] | None = None
    guide_questions: list[str] | None = None
    reason: Literal["out_of_scope", "too_broad"] | None = None
```

### 6.2 `backend/agent/nodes/query_intention.py`

- `QueryOutPut` 扩展为：

```python
class QueryOutPut(BaseModel):
    should_continue: bool
    suggestions: list[str] = []
    reason: Literal["out_of_scope", "too_broad"] | None = None
```

- 判定为不继续时，推送带澄清信息的事件：

```python
if result.should_continue:
    writer(StepSchema(node="query_intentions", status="success"))
else:
    writer(
        StepSchema(
            node="query_intentions",
            status="success",
            guide_questions=result.suggestions,
            reason=result.reason or "out_of_scope",
        )
    )
```

- 其余逻辑不变；图仍在 `should_continue=False` 时直接 `END`，因此**不会执行查询、不会产生结果**。

### 6.3 `backend/agent/prompts/query_intention.md`

补充判定类别与 `reason` 输出：

- `too_broad`：请求全量明细/全部记录/导出所有数据/无聚合无筛选的清单类问题，
  例如“把所有订单数据都给我”“导出全部订单”“查一下所有数据”。
- `out_of_scope`：与本项目数据模型完全无关，或涉及不存在的表/字段/指标。
- 仍属于数据分析范畴、但缺少指标/维度/时间范围/筛选条件的问题，也归为 `too_broad`，引导补充。
- 注意区分：
  - “所有省份的 GMV 是多少”是合法聚合问题（有明确指标与分组维度），应 `should_continue=true`；
  - “把所有订单数据给我”是无聚合的全量明细，应 `should_continue=false, reason=too_broad`。
- 输出 JSON 只包含 `should_continue`、`suggestions`、`reason` 三个键；`should_continue=true` 时 `reason=null`。
- 增加 too_broad 的示例。

### 6.4 可选增强（不在本期必做）

- 在 `StreamingResponse` 上补 `Cache-Control: no-cache`、`X-Accel-Buffering: no`，便于生产环境反代不缓冲。
- 后端日志记录完整 SQL 即可，前端不需要。

---

## 7. 前端技术选型与目录

### 7.1 技术栈

| 项 | 选择 | 理由 |
|---|---|---|
| 构建 | Vite | Vue3 标准、快 |
| 框架 | Vue 3（Composition API + `<script setup>`） | 用户指定 |
| 语言 | TypeScript（strict） | 用户指定 |
| 状态 | Pinia | 会话消息跨组件共享；单 store 足够 |
| UI 组件 | Element Plus | 表格、分页、输入、消息提示开箱即用，中文场景成熟 |
| 样式 | 原生 CSS + CSS Variables | 不额外引入 Tailwind，避免与组件库样式体系冲突 |
| 测试 | Vitest（仅纯函数单测：SSE 解析、事件归类、表格列推导） | 轻量、必要 |
| 网络 | 原生 `fetch` | 需 POST + 手动 SSE 解析 |

### 7.2 目录结构

```
frontend/
├── index.html
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tsconfig.app.json
├── tsconfig.node.json
├── .env.development            # VITE_API_BASE_URL=/api
├── .env.production             # 生产按部署方式配置
├── .env.example
├── README.md                   # 启动方式、接口说明
├── src/
│   ├── main.ts                 # createApp + Pinia + Element Plus
│   ├── App.vue                 # 单页布局
│   ├── env.d.ts
│   ├── api/
│   │   ├── client.ts           # fetch 封装、错误类型
│   │   └── agent.ts            # queryAgentStream(query, onEvent, signal)
│   ├── types/
│   │   └── agent.ts            # StepEvent / ChatTurn / ResultData 等
│   ├── composables/
│   │   ├── useSseParser.ts     # 纯函数：字节流 → StepEvent
│   │   └── useAgentQuery.ts    # 一次运行的状态机与事件处理
│   ├── stores/
│   │   └── chat.ts             # 会话列表、当前运行、发送/停止动作
│   ├── components/
│   │   ├── AppHeader.vue
│   │   ├── MessageList.vue
│   │   ├── UserMessage.vue
│   │   ├── AssistantMessage.vue
│   │   ├── StepTimeline.vue
│   │   ├── ClarifyCard.vue
│   │   ├── ResultTable.vue
│   │   ├── QueryComposer.vue
│   │   ├── EmptyState.vue
│   │   └── ErrorNotice.vue
│   ├── constants/
│   │   └── nodes.ts            # 节点顺序 + 中文标签 + 示例问题
│   ├── utils/
│   │   ├── format.ts           # 值格式化、单元格转字符串
│   │   └── csv.ts              # 客户端导出 CSV
│   └── assets/styles/
│       ├── tokens.css          # 颜色/间距/圆角变量
│       └── base.css
└── tests/
    ├── sse-parser.test.ts
    └── turn-derive.test.ts
```

---

## 8. 关键实现要点

### 8.1 SSE 解析（`api/agent.ts` + `useSseParser.ts`）

```ts
export async function queryAgentStream(
  query: string,
  onEvent: (e: StepEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${import.meta.env.VITE_API_BASE_URL}/agent/query`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({ query }),
    signal,
  })
  if (!res.ok) throw new ApiError(`HTTP ${res.status}`, res.status)
  if (!res.body) throw new ApiError('当前浏览器不支持流式读取')

  const reader = res.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    buffer = drainFrames(buffer, onEvent)   // 纯函数，便于单测
  }
  // 处理末尾残留 buffer（若服务端最后没有空行）
  drainFrames(buffer + '\n\n', onEvent)
}
```

`drainFrames` 规则：

- 用 `/\r?\n\r?\n/` 切帧，保留未闭合的尾部。
- 每个帧只取 `data:` 开头的行，去掉前缀后 `\n` 拼接。
- `JSON.parse` 失败：`console.warn` 并跳过该帧，**不中断流**。
- 忽略注释行（`:` 开头）与其他字段（`event:`、`id:`）。
- 用 `decoder.decode(value, { stream: true })` 防止多字节中文被截断。

### 8.2 步骤时间线（`StepTimeline.vue`）

固定节点顺序（并行节点按此顺序插入）：

| node | 中文标签 |
|---|---|
| query_intentions | 理解问题 |
| keywords_injest | 提取关键词 |
| qdrant_columns_search | 召回相关字段 |
| qdrant_metrics_search | 召回指标 |
| es_fultext_search | 召回枚举值 |
| merge_infos | 汇总候选信息 |
| filter_tables | 筛选数据表 |
| filter_metrics | 筛选指标 |
| add_extra_context | 补充数据库上下文 |
| generate_sql | 生成查询 |
| validate_sql | 校验查询 |
| correct_sql | 修正查询 |
| execute_sql | 执行查询 |

渲染规则：

- 只渲染已经收到事件的节点（不提前显示全部，避免泄露内部空跑）。
- 收到新节点事件时按固定顺序插入，而不是按到达顺序追加。
- 同一节点重复事件（校验/修正重试环）更新原条目，并累加 `attempts`；标签可显示“第 2 次校验”。
- `running` 显示旋转图标，`success` 对勾，`failed` 红色感叹号。
- 步骤区在流结束后默认折叠为“完成 N 个步骤”；`STREAMING` 时默认展开。
- 记录首个事件到结束的耗时，展示“用时 3.2s”（可选，但计划包含）。

### 8.3 结果表格（`ResultTable.vue`）

- `data: Record<string, unknown>[]` 可能为空数组。
- 列名 = 所有行 key 的并集（防止行结构不一致），按首行顺序优先，其余追加。
- 单元格：
  - `null/undefined` → 灰色 “-”；
  - `Date`/ISO 时间字符串原样显示；
  - 对象/数组 → `JSON.stringify` 后截断，tooltip 展示全文；
  - 长文本省略号 + tooltip。
- 客户端分页（默认 20 行/页），显示“共 N 行”。
- 空结果：显示“没有匹配的数据”，但仍算成功完成（不是错误）。
- 导出 CSV：UTF-8 带 BOM，避免 Excel 中文乱码；文件名 `nl2sql-result-<timestamp>.csv`。
- 不在表格上方展示 SQL；不展示后端 state 中的 `sql_info`。

### 8.4 错误展示

- 普通节点失败：时间线标红，消息卡底部显示安全错误文案。
- **原始错误只在 LLM 节点白名单内展示**：`query_intentions` / `keywords_injest` /
  `filter_tables` / `filter_metrics` 可以显示后端原始 `error`。
- SQL 相关节点（`generate_sql` / `validate_sql` / `correct_sql` / `execute_sql`）、
  数据库/检索相关节点（`merge_infos` / `add_extra_context` / `qdrant_*` / `es_fultext_search`）
  以及未知节点，一律只显示通用文案，**不渲染后端原始 `error`**，避免夹带 SQL 或连接信息。
- 前端 `console` 对敏感节点只记录节点名；仅 LLM 节点记录原始错误。
- 网络/HTTP 错误：显示“无法连接分析服务，请确认后端已启动”，带“重试”按钮。
- 流中断且无结果：见 §8.5。

### 8.5 流结束兜底

流 EOF 后按优先级判定：

1. 已有 `flush` 结果 → `DONE`。
2. 已有澄清事件 → `CLARIFY`。
3. 最后事件是 `query_intentions.success` 且之后没有任何其他节点 → **本期后端不改，这是澄清的唯一识别信号**，按 `CLARIFY`（通用文案）处理。
4. 存在失败事件 → `ERROR`，优先展示失败步骤文案。
5. 其他（有步骤但无结果、无失败）→ `ERROR`：“未得到查询结果，请重试或调整问题”。

### 8.6 会话与并发

- `chat` store 保存 `ChatTurn[]`，`role: 'user' | 'assistant'`。
- 发送时先 append 用户消息，再创建助手占位消息并开始流式更新。
- 新消息发送前滚动到底部；流式更新时若用户正在向上滚动，不强制滚动（`isNearBottom` 判断）。
- 只允许一个 `AbortController`；停止时 `abort()`，将助手消息标记为 `ABORTED`，保留已收到步骤，显示“已停止生成”。
- 组件卸载/页面刷新不持久化，无需清理后端资源（后端流随请求断开结束）。
- 请求无超时自动中断；用户可手动停止。可选：120s 后自动提示“耗时较长”。

### 8.7 开发代理与部署

`vite.config.ts`：

```ts
server: {
  port: 5173,
  proxy: {
    '/api': {
      target: 'http://127.0.0.1:8000',
      changeOrigin: true,
      rewrite: (p) => p.replace(/^\/api/, ''),
    },
  },
}
```

- 开发：`VITE_API_BASE_URL=/api`，请求 `/api/agent/query` → `http://127.0.0.1:8000/agent/query`。
- 生产：同源部署时 `VITE_API_BASE_URL` 置空或指向网关；反代需关闭缓冲：

```nginx
proxy_buffering off;
proxy_cache off;
proxy_read_timeout 300s;
```

---

## 9. 界面与视觉方向

- 风格：克制的“数据分析工作台”，浅色底、单一强调色（建议靛蓝/青绿二选一），不使用模板化紫渐变。
- 字体：系统中文字体栈 + 等宽字体用于数字（`ui-monospace`）。
- 消息气泡：用户消息靠右、浅色底；助手消息占满宽度、卡片式，过程与结果分区清晰。
- 步骤时间线用竖向点线连接；运行态有轻微脉冲动画，`prefers-reduced-motion` 时关闭。
- 表格：粘性表头、斑马纹、数字右对齐；列很多时横向滚动。
- 响应式：<768px 时头部精简、表格横向滚动、输入框全宽。
- 空状态：标题 + 一句话说明 + 4 个示例问题 chips。
- 可访问性：所有状态图标配有文字，按钮有 `aria-label`，焦点可见。

---

## 10. 验收标准

### 10.1 功能

- [ ] 输入正常聚合问题（如“各省份的 GMV 是多少？”），步骤时间线实时更新，结束后出现结果表格。
- [ ] 结果表格列名动态来源于返回数据；空结果显示“没有匹配的数据”。
- [ ] 导出 CSV 中文不乱码。
- [ ] 输入“把所有订单数据都给我 / 导出全部数据 / 查一下所有数据”：
  - [ ] 后端不执行查询（无 `execute_sql` flush 事件）；
  - [ ] 前端出现通用澄清卡片（本期后端不返回 `reason`，不区分两类原因），说明需补充信息，并展示默认示例问题；
  - [ ] 输入框仍可用；用户补充后再次提交，能正常得到结果。
- [ ] 输入无关问题（如“今天天气怎么样”）：流在 `query_intentions` 后结束，前端出现同一张通用澄清卡片（本期不区分 `out_of_scope`）。
- [ ] 任意时刻可点击“停止”，流被中断，页面不报未捕获异常。
- [ ] 后端未启动时，提示连接失败并可重试。
- [ ] 界面任何位置都不出现 SQL 语句；SQL 相关节点失败时不显示原始错误。
- [ ] 页面刷新后历史清空（符合非目标）。

### 10.2 技术

- [ ] `npm run build` 通过（`vue-tsc` 无类型错误）。
- [ ] `npm run test` 通过（SSE 解析：多字节中文、分帧、坏 JSON、EOF；事件归类；列推导）。
- [ ] 无 `any` 滥用；`StepEvent` 字段对 null/缺失均做防御。
- [ ] 三路并行节点事件乱序到达时，时间线顺序稳定。
- [ ] 校验重试环重复事件不产生重复时间线条目。

### 10.3 联调用例（手动）

1. 正常聚合：`各省份的 GMV 是多少？`
2. 全量明细：`帮我把所有订单明细导出来` → 通用澄清卡片 → 补充 `按地区统计 GMV` → 结果。
3. 边界合法：`所有省份的 GMV 是多少？` → 应按正常聚合执行（不是全量拦截）。
4. 越界：`今天天气怎么样？` → 通用澄清卡片（本期不区分 `out_of_scope` 文案）。
5. 重试环：构造一个需要修正的查询（或临时 mock 校验失败）→ 时间线出现“第 2 次校验”，不重复条目。
6. 中途停止 / 后端离线 / 空结果。

---

## 11. 实施里程碑（等待用户安排后按序执行）

| 阶段 | 内容 | 产出 |
|---|---|---|
| M0 | 冻结接口契约（本文 §5） | 前后端确认字段 |
| M1 | ~~后端最小改造（§6）~~ **本期暂缓（用户决策）** | 前端走 §8.5 兜底 |
| M2 | 前端脚手架（Vite + Vue3 + TS + Pinia + Element Plus）与目录 | 可启动空白页 |
| M3 | SSE 客户端 + Pinia 会话状态机 | 控制台可看到事件；消息可发送/停止 |
| M4 | 步骤时间线 + 错误处理 | 过程可视化 |
| M5 | 结果表格 + CSV + 空结果 | 完整正常链路 |
| M6 | 澄清卡片 + 兼容兜底 + 示例 chips | 全量请求拦截体验 |
| M7 | 视觉打磨、响应式、单测、README | 可演示版本 |

每个阶段结束进行一次手动回归；不在 M0 之前动代码。

**实施结果（2026-12-17）**：M2–M7 已完成，M1 未实施（后端零改动，走 §8.5 兜底）。
验证：`npm test` 63/63、`npm run build` 通过；用 mock SSE 后端 + Playwright 覆盖正常聚合、
全量澄清、节点失败、校验重试环、中途停止、空结果、CSV 下载（BOM/中文）、HTTP 500 离线提示、
刷新清空。真实后端因 `DB_HOST` / `DB_PWD` / `LLM_API_KEY` 等环境变量未配置，未做真实链路联调。

---

## 12. 运行命令（实施后使用）

```bash
# 后端（在 backend/）
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# 或：.venv/Scripts/python -m uvicorn main:app --port 8000 --reload

# 前端（在 frontend/）
npm install
npm run dev        # http://localhost:5173
npm run build
npm run test
```

后端依赖环境变量：`DB_HOST / DB_PORT / DB_USER / DB_PWD / LLM_API_KEY`。

---

## 13. 风险与决策记录

| 风险/决策 | 处理 |
|---|---|
| 全量判定是语义问题，前端无法可靠判断 | 由后端 `query_intentions` LLM 判定；前端只呈现 `reason` |
| 旧后端不返回 `reason` | 前端兜底：无结果 + 最后为意图节点 → 通用澄清卡片 |
| 后端改造本期不做（2026-12-17 决策） | 前端走 §8.5 兜底；后续实施 §6 后自动区分两类原因 |
| 并行事件乱序 | 固定节点顺序 + 按 node 更新 |
| 重试环重复事件 | 以 node 为 key 更新，累计 attempts |
| 错误信息可能夹带 SQL/连接信息 | 仅 LLM 节点显示原文；其余节点（含未知）只显示通用文案，console 仅记节点名 |
| POST 无法用 EventSource | fetch + ReadableStream 手动解析；有单测 |
| 后端流无 `[DONE]` | 以 EOF 结束；末尾残留帧补空行解析 |
| 长耗时/反代缓冲 | 支持手动停止；生产反代关闭 buffering |
| 会话上下文 | 本期每次提问独立，不做多轮语义合并 |
| UI 库 | Element Plus（已确认） |
| 建议 chip 点击 | 填入输入框并聚焦，不自动发送（我的选择） |

---

## 14. 已确认与待确认

**已确认**

- 前端 Vue 3 + TypeScript。
- UI 组件库采用 Element Plus。
- 页面形态：对话式工作台（聊天流 + 步骤时间线 + 结果表 + 澄清卡）。
- 前端只接收最终结果，不接收/不展示 SQL 语句。
- **本期不改后端**（`StepSchema` / `query_intentions` / prompt 均不动），前端按 §8.5 兜底；
  接受“无法区分 `too_broad` 与 `out_of_scope`”的体验差异。
- **实施已完成（2026-12-17）**：`frontend/` 已建成，M2–M7 完成并验证。
- 结果表 CSV 导出：包含（已实现，UTF-8 BOM）。
- 聊天记录不持久化：按默认不做（刷新即清空，已验证）。

**待确认**

- 无。

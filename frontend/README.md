# 数据问答工作台（前端）

基于业务数据仓库的 NL2SQL 问答系统前端，单页对话式工作台。用户用自然语言提问，
后端 LangGraph 流式返回执行过程，最终结果以表格展示。

## 功能

- 发送问题后通过 SSE 实时展示执行步骤（理解问题、召回字段/指标、生成/校验/执行查询等）。
- 最终结果动态列表格：列名来自返回数据，客户端分页（20 行/页），支持 CSV 导出（UTF-8 BOM）。
- 全量明细 / 越界请求由后端意图节点拦截，前端展示澄清卡片与建议问题；点击建议只填入输入框，不自动发送。
- 不接收、不展示 SQL；SQL 相关节点失败时只显示通用文案，原始错误不进入界面。
- 单页、无路由、无登录、无会话持久化；同一时间只允许一个进行中的请求，可随时停止。

## 技术栈

Vite 8 + Vue 3.5（Composition API + `<script setup>`）+ TypeScript（strict）+ Pinia + Element Plus。
测试使用 Vitest（纯函数单测：SSE 分帧、事件归类、列推导、CSV、格式化、澄清文案）。

## 启动

先启动后端（默认 `http://127.0.0.1:8000`，见项目根目录 `CLAUDE.md`）。

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # vue-tsc 类型检查 + 生产构建
npm run test     # vitest run
```

开发期由 `vite.config.ts` 代理：`/api/agent/query` → `http://127.0.0.1:8000/agent/query`。

### 环境变量

| 变量 | 开发默认 | 说明 |
|---|---|---|
| `VITE_API_BASE_URL` | `/api` | 接口前缀；生产同源部署可置空（请求 `/agent/query`），经网关时填网关前缀 |

参考 `.env.development`、`.env.production`、`.env.example`。

## 接口约定

- `POST /agent/query`，请求体 `{ "query": string }`，响应 `text/event-stream`。
- 每个事件为 `data: {json}\n\n`，字段：`node / status / error / flush / data`。
- 最终结果：`flush=true` 且 `data` 为数组的事件（`execute_sql` 节点）。
- 流结束以 EOF 为信号，后端不发送 `[DONE]`。
- 后端当前不发送 `guide_questions` / `reason`：当流在 `query_intentions.success` 后结束时，
  前端按澄清处理并展示通用文案。若后端后续补充这两个字段，前端会自动启用分类文案与后端建议问题。

## 目录结构

```
src/
├── main.ts                 # createApp + Pinia + Element Plus
├── App.vue                 # 单页布局与滚动跟随
├── api/                    # fetch + SSE 解析、请求错误
├── composables/            # SSE 分帧、单次运行状态机
├── stores/chat.ts          # 会话列表与发送/停止
├── components/             # 消息、时间线、结果表、澄清卡、输入框
├── constants/nodes.ts      # 节点顺序/中文标签/示例问题
├── types/agent.ts          # 接口与页面类型
├── utils/                  # 事件归约、格式化、CSV、澄清文案
└── assets/styles/          # 设计变量与基础样式
tests/                      # 纯函数单测
```

## 生产部署

同源部署时把 `VITE_API_BASE_URL` 置空，并让 `/agent/query` 可达。反向代理需关闭缓冲，
避免 SSE 被整体缓存：

```nginx
location /agent/ {
    proxy_buffering off;
    proxy_cache off;
    proxy_read_timeout 300s;
    proxy_pass http://127.0.0.1:8000;
}
```

安全性：界面不展示 SQL 或数据库连接信息；SQL、数据库、检索相关节点（含未知节点）失败只显示通用文案，
控制台仅记录节点名。只有纯 LLM 节点会在控制台记录原始错误，便于排查。
金额、时间等按后端返回值原样展示，前端不做口径换算。

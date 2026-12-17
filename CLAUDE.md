# 项目默认规则

本文件只记录整个项目的长期默认规则；具体任务的方案与实施计划放在 `docs/plans/` 下。

## 项目概览

- 项目：基于业务数据仓库的 NL2SQL 问答系统。
- 目录：
  - `backend/`：已有，FastAPI + LangGraph，MySQL 元数据库/业务库 + Qdrant + Elasticsearch。
  - `frontend/`：计划新增，Vue 3 + TypeScript 单页工作台。
  - `docker/`：本地依赖服务。
  - `docs/plans/`：实施计划与设计文档。
- 当前前端实施计划：`docs/plans/2026-12-17-nl2sql-frontend-plan.md`。

## 目录职责

- `backend/api`：HTTP 路由、请求/响应协议，不写业务逻辑。
- `backend/agent`：LangGraph 节点、状态、prompt；节点流程未经确认不要改动。
- `backend/repo`：MySQL / Qdrant / ES 数据访问。
- `backend/dtos`：层间数据模型；`backend/models`：ORM。
- `frontend/src/api`：请求与 SSE 解析；`frontend/src/stores`：页面状态；组件不直接发请求。

## 技术栈与启动

后端（工作目录 `backend/`）：

```bash
uv run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

必需环境变量：`DB_HOST / DB_PORT / DB_USER / DB_PWD / LLM_API_KEY`。

前端（工作目录 `frontend/`，实施后）：

```bash
npm install
npm run dev      # http://localhost:5173
npm run build    # 含 vue-tsc 类型检查
npm run test
```

技术栈：Vite + Vue 3（Composition API + `<script setup>`）+ TypeScript（strict）+ Pinia + Element Plus。

## 接口约定（不可随意更改）

- 查询接口：`POST /agent/query`，请求 `{"query": string}`，响应 `text/event-stream`。
- 事件结构 `StepSchema`：`node / status / error / flush / data / guide_questions / reason`。
- 最终结果只通过 `flush=true` + `data` 返回。
- **禁止把 SQL 文本（`sql_info` / 生成的 SQL）发送给前端，UI 任何位置不得展示 SQL 语句。**
  SQL 相关节点失败时前端只显示通用提示，原始错误仅写 `console`。
- 全量明细/导出全部数据的请求必须由后端 `query_intentions` 节点拦截：不执行查询、不返回数据，
  而是返回澄清信息，要求用户补充指标/维度/时间范围/筛选条件。
- 不新增查询接口、不改 LangGraph 节点流程，除非用户明确同意。

## 编码规范

- TypeScript 开启 strict；避免滥用 `any`；对接口/SSE 数据做 null 与字段缺失防御。
- 前后端字段保持同名；金额、时间等按后端返回值原样展示，前端不做业务口径换算。
- 后端保持 `api / agent / repo / dtos` 分层；prompt 修改需说明对意图判定的影响。
- 注释与文档使用中文；引入新依赖需说明用途。
- 单页应用，不引入路由；组件按职责拆分，不写超大组件。

## 安全与数据

- 不提交 `.env`、数据库口令、LLM Key；配置一律走环境变量。
- 不向前端日志/界面输出完整 SQL 或数据库连接信息。
- 开发期 CORS 可放宽，生产部署需收紧。

## 范围默认值

- 前端：单页、无登录、无路由、无会话持久化（刷新即清空）。
- 结果表：客户端分页 + CSV 导出（UTF-8 BOM）。
- 每次提问独立处理，不做多轮语义合并。
- 澄清建议点击后填入输入框，由用户确认发送。

## 环境注意事项（Windows）

- 使用 `python` 或 `uv run`，**不要直接调用 `python3`**：本项目环境中 `python3`
  命中 Microsoft Store 占位程序，退出码 49，会导致 Claude Code hook 报
  `PostToolUse:Bash hook failed`。项目内 hookify 的 hook 命令已改为 `python`。
- Git Bash 下路径使用正斜杠；命令需要 `cd` 时用绝对路径。

## 完成标准

- 前端改动：`npm run build` 与 `npm run test` 通过，并跑通对应手动联调用例。
- 后端改动：至少执行一次真实查询验证；涉及意图判定时验证“全量明细被拦截”与“合法聚合放行”。
- 提交/交付前确认：未泄露 SQL、未新增失败 hook、无未处理的控制台错误。

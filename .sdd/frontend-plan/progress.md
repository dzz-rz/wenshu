# SDD ledger — plan: docs/plans/2026-12-17-nl2sql-frontend-plan.md

## Setup

- Ruling: 项目不是 git 仓库，用户未要求提交 — 不初始化 git、不做 worktree/commit；用本 ledger 记录进度，逐任务跑测试。若判断有误：无提交历史可回溯，靠 ledger 与测试日志。
- Ruling: 配置/脚手架文件（package.json、vite/ts 配置、main.ts、index.html、占位 App.vue）按 TDD 的“配置/生成代码”例外处理，不写单测；行为逻辑一律 RED→GREEN。用户已批准计划“仅纯函数单测”。若判断有误：纯 UI 行为无自动测试，靠 build + 手动联调兜底。
- Pre-flight: 后端零改动已核实（query_intentions 发 running→success 后 END；execute_sql 以 flush=true 返回 list[dict]）。无跨任务接口冲突。
- 环境: Node v24.12.0 / npm 11.10.1 / registry npmmirror 可用；无 git。

- Task 1 (M2 脚手架): complete — npm run build → success（仅 Element Plus 全量引入的 chunk-size 警告）。
  Ruling: Element Plus 全量引入，未加按需插件 — 单页应用、入口简单；若体积成问题再优化。成本：首包约 1MB（gzip 320KB）。
- Task 2 (M3 解析与纯逻辑): complete — npm test → 58/58；npm run build → success。
  Ruling: 在计划列出的两个测试文件外新增 clarify/format/csv 测试文件 — 纯函数必须 TDD 覆盖。成本：无。
  Ruling: SSE 请求与 DOM 下载属薄胶水，不写单测（计划限定“仅纯函数单测”），靠 build + 手动联调验证。成本：胶水层回归靠人工。

- Task 3 (M3 对接层): complete — npm test 63/63；npm run build → success。
- Task 4 (M4 时间线/错误): complete — Playwright+mock：重试环显示“第 2 次”，时间线无 SQL 文本；非 SQL 节点失败展示原始错误。
  Ruling: SQL 相关节点失败时完全不输出原始错误（计划 §8.4 说“原始错误写 console”，但 CLAUDE.md 安全规则“不向前端日志输出完整 SQL”更严格）— 成本：排查需看后端日志。
- Task 5 (M5 结果表/CSV): complete — 动态列、25 行分页、CSV 真实下载（文件名/BOM/中文/表头均验证）、空结果显示“没有匹配的数据”。
- Task 6 (M6 澄清/停止/离线): complete — 意图节点后结束的流→通用澄清卡；chip 只填入并聚焦；停止→“已停止生成”；刷新清空；HTTP 500→连接失败提示且头部“服务未连接”。
- Task 7 (M7 视觉/README): complete — 截图检查空态/结果/澄清/错误/重试/停止/离线；README 完成。
- 联调方式: 临时 mock SSE 后端（.sdd/frontend-plan/mock-backend.mjs）+ Playwright（playwright-core 临时安装在 .sdd/tools，未进入项目依赖）；真实后端因 DB_HOST/DB_PWD/LLM_API_KEY 等未配置未联调。成本：真实 LLM 链路待用户环境自测。

# 项目内插件清单

这些插件以 **`@skills-dir` 插件**形式存放：每个目录都含 `.claude-plugin/plugin.json`，放在项目 `.claude/skills/` 下会被 Claude Code 直接就地加载，不会复制到用户目录。

生效方式：在项目根目录（`wenshu1207/`）启动 Claude Code；已运行的会话执行 `/reload-plugins` 或重启。Claude Code 只读取启动目录的 `.claude/skills/`，不会向父目录搜索，所以不要从 `backend/` 里启动。

## A 档：Anthropic 官方

| 目录 | 内容 |
|---|---|
| `feature-dev` | 1 skill + 3 agents（探索/架构/评审） |
| `code-review` | PR 多 agent 评审命令（与内置 `/code-review` 功能有重叠） |
| `commit-commands` | `/commit` `/commit-push-pr` `/clean_gone` |
| `claude-md-management` | CLAUDE.md 审计/维护 |
| `code-simplifier` | 1 个代码简化 agent |
| `security-guidance` | 编辑时安全 hooks |
| `frontend-design` | 前端设计 skills |
| `pr-review-toolkit` | 6 个专项评审 agents |
| `skill-creator` | 创建/优化/评测 skill |
| `hookify` | 用 markdown 规则生成 hooks |
| `claude-code-setup` | 分析项目并推荐自动化配置 |
| `plugin-dev` | 插件开发工具包（53 skills） |
| `mcp-server-dev` | MCP server 开发（19 skills） |
| `pyright-lsp-local` | Python LSP（Pyright）。原名与用户级已装插件冲突，故改名本地化 |

## B 档：官方第三方 MCP

| 目录 | 运行依赖 |
|---|---|
| `context7` | 远程 HTTP，匿名可用；有 API key 可提高限额 |
| `github` | 需要环境变量 `GITHUB_PERSONAL_ACCESS_TOKEN` |
| `playwright` | 本机 `npx`（已安装） |
| `serena` | 本机 `uvx`（已安装） |
| `linear` | 远程 HTTP，首次使用走 OAuth |
| `asana` | 安装后运行 `/asana-setup` 完成 OAuth 配置 |
| `firebase` | 本机 `npx`（已安装） |
| `terraform` | 本机 `docker`（已安装）+ 可选 `TFE_TOKEN` |
| `gitlab` | 远程 HTTP，首次使用走 OAuth/token |
| `laravel-boost` | 需要 `php`（本机未安装，当前不可用；项目也非 Laravel） |

## 未安装的部分

- 其他语言 LSP（TypeScript/Go/Rust/Java/C#/Kotlin/Ruby/PHP/Swift/Lua）：本项目是 Python，只装了 Pyright。
- 频道桥接（discord/telegram/imessage/fakechat）：需要 bot token，且用于从聊天软件遥控 Claude，按需再加。
- A 档里的小众项（math-*、claude-security、code-modernization、session-report、receipts、playground 等）：未装。

## 启用/禁用

`enabledPlugins` 在 `.claude/settings.json` 中，键名为 `<插件名>@skills-dir`。把某个值改成 `false` 即可在项目内禁用；删除目录可彻底移除。

## 更新

`@skills-dir` 插件不自动更新。需要更新时，从
`https://github.com/anthropics/claude-plugins-official` 下载对应插件目录覆盖本目录中的同名文件夹，然后重启或 `/reload-plugins`。

## 安全提醒

第三方 MCP server 会执行本地命令或访问网络。`playwright`/`serena` 首次运行会通过 npx/uvx 下载依赖；`terraform` 会拉取 Docker 镜像。请只在你信任的环境中使用。

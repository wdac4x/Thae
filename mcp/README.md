# mcp-drive · 仓库当网盘

单文件、零依赖（只用 Node 内置模块），同时支持 stdio 与 HTTP。

## 工具

| 工具 | 作用 |
| --- | --- |
| `drive_ls` | 列目录，`recursive:true` 递归全量 |
| `drive_read` | 读文本文件，二进制自动返 base64 |
| `drive_write` | 新建/覆盖，`base64:true` 写二进制 |
| `drive_append` | 追加写（台账、日志） |
| `drive_delete` | 删除单文件 |
| `drive_move` | 移动/重命名 |
| `drive_search` | 文件名 + 内容关键词搜索 |
| `drive_stat` | 大小、sha、提交、直链 |

## 环境变量

| 变量 | 必填 | 说明 |
| --- | --- | --- |
| `GITHUB_TOKEN` | 是 | repo 权限 PAT |
| `GITHUB_REPO` | 是 | `owner/name` |
| `GITHUB_BRANCH` | 否 | 默认 `main` |
| `MCP_PORT` | 否 | HTTP 端口，默认 8787 |
| `MCP_SECRET` | 否 | HTTP 鉴权串，`?k=` 或 Bearer |

## 启动

```bash
node server.mjs               # stdio
node server.mjs --http 8787   # HTTP
curl -s localhost:8787/health
```

# 奶蛙电子圣诞树 · Thae

两棵用 Canvas 画的电子圣诞树，手机和电脑都能直接打开，单文件、零依赖。

| 页面 | 给谁 | 说明 |
| --- | --- | --- |
| `her.html` | 给她（私人） | 暖粉色调的奶蛙树，树上落心；底卡片「打开我的信」逐段显示一封信 |
| `friends.html` | 给朋友玩 | 青绿色调的奶蛙树，点一下抽一条祝福（20 种签），同时炸彩纸 |
| `index.html` | 入口 | 两棵树的选择页 |

树的做法：8 层环形站位的小奶蛙围着中间细杆，层与层之间是发光椭圆环 + 环上小灯，顶部星芒带光晕，底部发光圆台，远处变暗变小做纵深。

## 网盘（仓库即网盘）

仓库本身当网盘用，`mcp/server.mjs` 是一个零依赖 MCP 服务器，把这些动作挂成工具：

`drive_ls` / `drive_read` / `drive_write` / `drive_append` / `drive_delete` / `drive_move` / `drive_search` / `drive_stat`

```bash
export GITHUB_TOKEN=<你的 PAT>
export GITHUB_REPO=wdac4x/Thae
node mcp/server.mjs              # stdio，给 Claude / Cursor / 豆包 等 MCP 客户端用
node mcp/server.mjs --http 8787  # HTTP 端点：POST http://127.0.0.1:8787/mcp
```

客户端配置（stdio）：

```json
{
  "mcpServers": {
    "drive": {
      "command": "node",
      "args": ["/绝对路径/mcp/server.mjs"],
      "env": { "GITHUB_TOKEN": "<PAT>", "GITHUB_REPO": "wdac4x/Thae", "GITHUB_BRANCH": "main" }
    }
  }
}
```


## AI 一句话（Gemini）

- 页面：`friends.html` 右下角「✨ 让 AI 现写一句」，调用 Gemini 现写祝福；网络不通时自动退回本地签。
- 服务端：`mcp/server.mjs` 的 `ai_ask` 工具，读环境变量 `GEMINI_API_KEY`。

```bash
export GEMINI_API_KEY=<你的 key>
node mcp/server.mjs
```

## 在线地址

Pages 开启后：`https://wdac4x.github.io/Thae/`

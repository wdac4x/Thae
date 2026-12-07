# 奶蛙电子圣诞树 · Thae

三棵电子圣诞树：两棵 Canvas 单文件版，一棵 three.js 的 3D 版，手机和电脑都能直接打开。

| 页面 | 给谁 | 说明 |
| --- | --- | --- |
| `her.html` | 给她（私人） | 暖粉色调的奶蛙树，树上落心；底卡片「打开我的信」逐段显示一封信 |
| `friends.html` | 给朋友玩 | 青绿色调的奶蛙树，点一下抽一条祝福（20 种签），同时炸彩纸 |
| `tree3d.html` | 3D 版 | 58 只 3D 奶蛙 + 4400 粒子，五种配色/五种阵型，可拖拽、可钻树心、点蛙冒爱心 |
| `index.html` | 入口 | 三棵树的选择页 |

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

## tree3d.html 的依赖与优化

- `three.min.js` 是 r128 本地副本（MIT，见 `LICENSE-three.txt`），页面优先读本地，CDN 只做兜底：断网、被墙也能开。
- 已做的优化：窄屏 dock/pill 收成 emoji 一屏排完（原来 774px 内容塞 364px 视口，后两个模式被裁）；竖屏相机拉远到 32 保证星星不被裁；灯光总强度从 4.35 降到 2.0 解决奶蛙顶光过曝发白；切后台暂停渲染；连续掉帧自动降 DPR；`og.png` 做微信/TG 分享封面。
- 已知未做：58 只蛙 × 12 个网格 ≈ 每帧 680 次 draw call，移动端偏重；改成 12 个 InstancedMesh 可降到 ~12 次，但会动到点击命中和换肤逻辑，属重构，没在这一轮动。

## 在线地址

- 入口：`https://wdac4x.github.io/Thae/`
- 给她：`https://wdac4x.github.io/Thae/her.html`
- 给朋友（带 AI）：`https://wdac4x.github.io/Thae/friends.html?k=<GEMINI_KEY>`
- 3D 树：`https://wdac4x.github.io/Thae/tree3d.html`

仓库根目录里的 `03_光年之约 (Lightyear Vow)_小件合集.7z（副本）`（20 MB）与两个 zip 是原始上传件，Pages 会一起发布；要瘦身仓库就挪到 Releases 或单独一个仓。

# 奶蛙电子圣诞树 · Thae

三棵电子圣诞树：两棵 Canvas 单文件版，一棵 three.js 的 3D 版，手机和电脑都能直接打开。

| 页面 | 给谁 | 说明 |
| --- | --- | --- |
| `for-her/` | 给她（私人） | 独立的缅甸语暖粉色奶蛙树，树上落心；底卡片打开缅甸语情书 |
| `her.html` | 旧链接兼容 | 自动跳转到独立的 `for-her/` 页面 |
| `friends.html` | 给朋友玩 | 青绿色调的奶蛙树，点一下抽一条祝福（20 种签），同时炸彩纸 |
| `tree3d.html` | 爱心 3D 版 | 58 只 3D 奶蛙 + 4400 粒子，五种配色/五种阵型，可拖拽、可钻树心、点蛙冒爱心 |
| `index.html` | 入口 | 三棵树的选择页 |

三种体验都能分别直接打开网页，不需要先进入入口页；Android APK 和 Windows 便携版也分别独立构建。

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
- 性能：58 只蛙的 15 种部件已合并成 15 个 `InstancedMesh`，整页每帧 draw call 从 682 降到 52（实测 55973 次绘制 / 82 帧 → 2340 / 45 帧）；点击命中改用 `instanceId`，换肤、圣诞帽开关都走实例化。

## 在线地址

- 入口：`https://wdac4x.github.io/Thae/`
- 给她（缅甸语独立页面）：`https://wdac4x.github.io/Thae/her/`
- 旧的给她链接会跳转：`https://wdac4x.github.io/Thae/her.html`
- 给朋友（不含 API key）：`https://wdac4x.github.io/Thae/friends/`
- 爱心 3D 树：`https://wdac4x.github.io/Thae/heart/`
- 原始页面地址仍可用：`for-her/`、`friends.html`、`tree3d.html`

直接把对应网址发给朋友即可；短路径会跳到各自独立页面。「给她」页面内容没有访问控制，请只发给指定对象。不要把 Gemini API key 放进公开分享链接。

## iPhone / iPad 网页 App

网页已支持 PWA 和离线打开。用 iPhone 或 iPad 的 Safari 打开 [奶蛙树入口](https://wdac4x.github.io/Thae/)，点「分享」→「添加到主屏幕」，之后即可像 App 一样从桌面启动；三个树页面及 Three.js 本地资源会在首次联网访问后缓存。给她的缅甸语页面也可独立添加到主屏幕：在 Safari 打开 [她的专属页面](https://wdac4x.github.io/Thae/for-her/)，再点「分享」→「添加到主屏幕」。它有单独的 PWA 清单和离线缓存，不会和其他页面共用安装范围。首次安装需要网络。iOS 请用 Safari 添加，其他内置浏览器可能没有此选项。

## Android 与 Windows 下载

每次发布会分别提供三种体验各自的 Android APK 和 Windows x64 便携版，见 [GitHub Releases](https://github.com/wdac4x/Thae/releases/latest)。Android 安装包为可侧载的 debug 签名 APK（不是 Play 商店版本）；Windows 版是免安装便携 EXE，首次运行时 SmartScreen 可能显示未识别发布者提示。

安装包由 GitHub Actions 云端构建，不需要在本机安装 Android Studio 或编译工具。发布新版本时推送 `app-v*` 标签即可触发六个独立安装包的构建和发布；构建产物也会在对应 Actions run 中保留 14 天。

计划使用的自定义短域名 `thae.geminilaunch.org` 需要先在域名/DNS 控制台指向 Pages 并完成域名验证；域名接通后，三种页面可分别使用 `/her/`、`/friends/`、`/heart/` 路径。

原始上传件（20 MB 的 7z 合集 + index.zip + README.zip）已移到 [Releases › assets-v1](https://github.com/wdac4x/Thae/releases/tag/assets-v1)，仓库只留源码，Pages 不再跟着发布 21 MB 附件：

- 7z 合集：https://github.com/wdac4x/Thae/releases/download/assets-v1/lightyear-vow-small-pieces.7z
- index.zip：https://github.com/wdac4x/Thae/releases/download/assets-v1/index.zip
- README.zip：https://github.com/wdac4x/Thae/releases/download/assets-v1/README.zip

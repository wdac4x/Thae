#!/usr/bin/env node
/**
 * mcp-drive — 把 GitHub 仓库当网盘用的 MCP 服务器
 * 零依赖，单文件。支持 stdio 与 HTTP(Streamable) 两种传输。
 *
 * 环境变量：
 *   GITHUB_TOKEN   必填，repo 权限的 PAT
 *   GITHUB_REPO    必填，owner/name，例如 wdac4x/Thae
 *   GITHUB_BRANCH  可选，默认 main
 *   MCP_PORT       可选，HTTP 模式端口，默认 8787
 *   MCP_SECRET     可选，HTTP 模式鉴权串（?k=xxx 或 Authorization: Bearer xxx）
 *
 * 运行：
 *   node server.mjs                # stdio（给 MCP 客户端用）
 *   node server.mjs --http 8787    # HTTP 端点 POST /mcp
 */
import http from 'node:http';
import { createInterface } from 'node:readline';

const TOKEN = process.env.GITHUB_TOKEN || '';
const REPO = process.env.GITHUB_REPO || '';
const BRANCH = process.env.GITHUB_BRANCH || 'main';
const PORT = Number(process.env.MCP_PORT || 8787);
const SECRET = process.env.MCP_SECRET || '';
const GKEY = process.env.GEMINI_API_KEY || '';

if (!TOKEN || !REPO) {
  console.error('[mcp-drive] 需要设置 GITHUB_TOKEN 与 GITHUB_REPO');
  process.exit(1);
}

const API = 'https://api.github.com';
const SERVER = { name: 'mcp-drive', version: '1.0.0' };

async function gh(path, opts = {}) {
  const res = await fetch(API + path, {
    method: opts.method || 'GET',
    headers: {
      Authorization: `token ${TOKEN}`,
      Accept: 'application/vnd.github+json',
      'X-GitHub-Api-Version': '2022-11-28',
      'User-Agent': 'mcp-drive',
      ...(opts.body ? { 'Content-Type': 'application/json' } : {}),
      ...(opts.headers || {})
    },
    body: opts.body ? JSON.stringify(opts.body) : undefined
  });
  const text = await res.text();
  let data = null;
  try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  if (!res.ok) {
    const msg = (data && data.message) || text || res.statusText;
    const err = new Error(`GitHub ${res.status}: ${msg}`);
    err.status = res.status;
    throw err;
  }
  return data;
}

const enc = (p) => p.split('/').map(encodeURIComponent).join('/');
const norm = (p) => String(p || '').replace(/^\/+|\/+$/g, '');
const join = (a, b) => (a ? `${norm(a)}/${b}` : b);
const isText = (name) => /\.(html?|css|js|mjs|cjs|json|md|txt|svg|csv|yml|yaml|xml|sh|py|go|ts|tsx|jsx|toml|ini|log)$/i.test(name);

async function getFile(path) {
  try {
    return await gh(`/repos/${REPO}/contents/${enc(norm(path))}?ref=${BRANCH}`);
  } catch (e) {
    if (e.status === 404) return null;
    throw e;
  }
}

async function listDir(path, recursive = false) {
  if (!path && recursive) {
    const t = await gh(`/repos/${REPO}/git/trees/${BRANCH}?recursive=1`);
    return (t.tree || []).map((n) => ({ path: n.path, type: n.type === 'tree' ? 'dir' : 'file', size: n.size || 0 }));
  }
  if (recursive) {
    const t = await gh(`/repos/${REPO}/git/trees/${BRANCH}:${enc(norm(path))}?recursive=1`);
    return (t.tree || []).map((n) => ({ path: join(path, n.path), type: n.type === 'tree' ? 'dir' : 'file', size: n.size || 0 }));
  }
  const data = await gh(`/repos/${REPO}/contents/${enc(norm(path))}?ref=${BRANCH}`);
  if (Array.isArray(data)) {
    return data.map((n) => ({ path: n.path, type: n.type === 'dir' ? 'dir' : 'file', size: n.size || 0, sha: n.sha }));
  }
  return [{ path: data.path, type: 'file', size: data.size || 0, sha: data.sha }];
}

async function putFile(path, content, message, base64 = false) {
  const existing = await getFile(path);
  const body = {
    message: message || `${existing ? 'update' : 'add'}: ${norm(path)}`,
    content: base64 ? content : Buffer.from(content, 'utf8').toString('base64'),
    branch: BRANCH
  };
  if (existing && existing.sha) body.sha = existing.sha;
  const r = await gh(`/repos/${REPO}/contents/${enc(norm(path))}`, { method: 'PUT', body });
  return { path: norm(path), sha: r.content && r.content.sha, commit: r.commit && r.commit.sha, size: r.content && r.content.size };
}

async function delFile(path, message) {
  const existing = await getFile(path);
  if (!existing) throw new Error(`不存在: ${path}`);
  const r = await gh(`/repos/${REPO}/contents/${enc(norm(path))}`, {
    method: 'DELETE',
    body: { message: message || `delete: ${norm(path)}`, sha: existing.sha, branch: BRANCH }
  });
  return { path: norm(path), deleted: true, commit: r.commit && r.commit.sha };
}

const TOOLS = [
  {
    name: 'drive_ls',
    description: '列出网盘（仓库）目录内容。path 为空表示根目录，recursive=true 递归列出全部文件。',
    inputSchema: {
      type: 'object',
      properties: { path: { type: 'string' }, recursive: { type: 'boolean' } }
    }
  },
  {
    name: 'drive_read',
    description: '读取网盘中的文本文件内容（自动 UTF-8 解码；二进制返回 base64）。',
    inputSchema: { type: 'object', properties: { path: { type: 'string' } }, required: ['path'] }
  },
  {
    name: 'drive_write',
    description: '写入或覆盖网盘文件。自动创建；默认为 UTF-8 文本，base64=true 时按二进制写入。',
    inputSchema: {
      type: 'object',
      properties: {
        path: { type: 'string' },
        content: { type: 'string' },
        message: { type: 'string' },
        base64: { type: 'boolean' }
      },
      required: ['path', 'content']
    }
  },
  {
    name: 'drive_append',
    description: '在文件末尾追加文本（日志、台账类文件用），不存在则新建。',
    inputSchema: {
      type: 'object',
      properties: { path: { type: 'string' }, content: { type: 'string' }, message: { type: 'string' } },
      required: ['path', 'content']
    }
  },
  {
    name: 'drive_delete',
    description: '删除网盘文件。需明确指定 path。',
    inputSchema: { type: 'object', properties: { path: { type: 'string' }, message: { type: 'string' } }, required: ['path'] }
  },
  {
    name: 'drive_move',
    description: '移动或重命名文件（先写新路径，再删旧路径）。',
    inputSchema: {
      type: 'object',
      properties: { from: { type: 'string' }, to: { type: 'string' } },
      required: ['from', 'to']
    }
  },
  {
    name: 'drive_search',
    description: '在网盘内按文件名或内容关键词搜索（只搜文本类文件）。',
    inputSchema: {
      type: 'object',
      properties: { query: { type: 'string' }, path: { type: 'string' }, limit: { type: 'number' } },
      required: ['query']
    }
  },
  {
    name: 'drive_stat',
    description: '查看单个文件或目录的元信息（大小、sha、提交、直链）。',
    inputSchema: { type: 'object', properties: { path: { type: 'string' } }, required: ['path'] }
  },
  {
    name: 'ai_ask',
    description: '用 Gemini 生成文本（需要 GEMINI_API_KEY）。prompt 直接传入；model 可选，默认 gemini-2.5-flash。',
    inputSchema: {
      type: 'object',
      properties: { prompt: { type: 'string' }, model: { type: 'string' }, temperature: { type: 'number' } },
      required: ['prompt']
    }
  }
];

async function runTool(name, args = {}) {
  switch (name) {
    case 'drive_ls': {
      const items = await listDir(args.path || '', !!args.recursive);
      return { count: items.length, branch: BRANCH, items };
    }
    case 'drive_read': {
      const f = await getFile(args.path);
      if (!f || Array.isArray(f)) throw new Error(`不是文件: ${args.path}`);
      const buf = Buffer.from(f.content || '', 'base64');
      const text = isText(f.name) ? buf.toString('utf8') : buf.toString('base64');
      return { path: f.path, size: f.size, sha: f.sha, encoding: isText(f.name) ? 'utf8' : 'base64', content: text };
    }
    case 'drive_write':
      return await putFile(args.path, args.content, args.message, !!args.base64);
    case 'drive_append': {
      const f = await getFile(args.path);
      let base = '';
      if (f && !Array.isArray(f)) base = Buffer.from(f.content || '', 'base64').toString('utf8');
      if (base && !base.endsWith('\n')) base += '\n';
      return await putFile(args.path, base + args.content, args.message || `append: ${norm(args.path)}`);
    }
    case 'drive_delete':
      return await delFile(args.path, args.message);
    case 'drive_move': {
      const f = await getFile(args.from);
      if (!f || Array.isArray(f)) throw new Error(`不是文件: ${args.from}`);
      const buf = Buffer.from(f.content || '', 'base64');
      const bin = !isText(f.name) || !isText(norm(args.to));
      const w = await putFile(args.to, bin ? buf.toString('base64') : buf.toString('utf8'), `move: ${args.from} -> ${args.to}`, bin);
      await delFile(args.from, `move: ${args.from} -> ${args.to}`);
      return { moved: true, from: norm(args.from), to: norm(args.to), sha: w.sha };
    }
    case 'drive_search': {
      const q = String(args.query || '').toLowerCase();
      const limit = Math.min(Number(args.limit || 20), 100);
      const all = await listDir(args.path || '', true);
      const hits = [];
      for (const it of all) {
        if (it.type !== 'file') continue;
        if (it.path.toLowerCase().includes(q)) { hits.push({ ...it, hit: 'name' }); if (hits.length >= limit) break; continue; }
        if (!isText(it.path)) continue;
        try {
          const f = await getFile(it.path);
          if (!f || Array.isArray(f)) continue;
          const body = Buffer.from(f.content || '', 'base64').toString('utf8');
          const idx = body.toLowerCase().indexOf(q);
          if (idx >= 0) {
            hits.push({ ...it, hit: 'content', snippet: body.slice(Math.max(0, idx - 40), idx + 80).replace(/\s+/g, ' ') });
            if (hits.length >= limit) break;
          }
        } catch { /* 单个文件出错不中断 */ }
      }
      return { query: args.query, count: hits.length, hits };
    }
    case 'drive_stat': {
      const f = await getFile(args.path);
      if (!f) throw new Error(`不存在: ${args.path}`);
      if (Array.isArray(f)) return { path: norm(args.path), type: 'dir', count: f.length };
      return {
        path: f.path, type: 'file', size: f.size, sha: f.sha,
        raw_url: f.download_url,
        html_url: f.html_url
      };
    }
    case 'ai_ask': {
      if (!GKEY) throw new Error('未配置 GEMINI_API_KEY');
      const model = args.model || 'gemini-2.5-flash';
      const body = {
        contents: [{ parts: [{ text: String(args.prompt) }] }],
        generationConfig: { temperature: typeof args.temperature === 'number' ? args.temperature : 0.9, maxOutputTokens: 1024 }
      };
      const res = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${GKEY}`,
        { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }
      );
      const data = await res.json();
      if (!res.ok) throw new Error(`Gemini ${res.status}: ${(data.error && data.error.message) || 'error'}`);
      const cand = data.candidates && data.candidates[0];
      const parts = cand && cand.content && cand.content.parts ? cand.content.parts : [];
      return { model, text: parts.map((p) => p.text || '').join('') };
    }
    default:
      throw new Error(`未知工具: ${name}`);
  }
}

async function handle(msg) {
  const { id, method, params } = msg || {};
  const reply = (result) => ({ jsonrpc: '2.0', id, result });
  const fail = (code, message) => ({ jsonrpc: '2.0', id, error: { code, message } });

  if (method === undefined) return null;

  switch (method) {
    case 'initialize':
      return reply({
        protocolVersion: (params && params.protocolVersion) || '2024-11-05',
        capabilities: { tools: { listChanged: false } },
        serverInfo: SERVER,
        instructions: `GitHub 仓库 ${REPO}:${BRANCH} 当网盘。用 drive_ls 浏览、drive_read 读、drive_write 写、drive_search 搜。`
      });
    case 'notifications/initialized':
    case 'notifications/cancelled':
      return null;
    case 'ping':
      return reply({});
    case 'tools/list':
      return reply({ tools: TOOLS });
    case 'tools/call': {
      const name = params && params.name;
      const args = (params && params.arguments) || {};
      try {
        const out = await runTool(name, args);
        return reply({ content: [{ type: 'text', text: JSON.stringify(out, null, 2) }] });
      } catch (e) {
        return reply({ content: [{ type: 'text', text: `错误: ${e.message}` }], isError: true });
      }
    }
    case 'resources/list':
      return reply({ resources: [] });
    case 'prompts/list':
      return reply({ prompts: [] });
    default:
      return fail(-32601, `Method not found: ${method}`);
  }
}

function startStdio() {
  const rl = createInterface({ input: process.stdin, crlfDelay: Infinity });
  rl.on('line', async (line) => {
    const s = line.trim();
    if (!s) return;
    let msg;
    try { msg = JSON.parse(s); } catch { return; }
    const res = await handle(msg);
    if (res) process.stdout.write(JSON.stringify(res) + '\n');
  });
}

function startHttp() {
  const server = http.createServer(async (req, res) => {
    const url = new URL(req.url, `http://localhost:${PORT}`);
    if (req.method === 'GET' && (url.pathname === '/' || url.pathname === '/health')) {
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ ok: true, server: SERVER, repo: REPO, branch: BRANCH }));
      return;
    }
    if (SECRET) {
      const k = url.searchParams.get('k');
      const auth = req.headers.authorization || '';
      if (k !== SECRET && !auth.includes(SECRET)) {
        res.writeHead(401, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'unauthorized' }));
        return;
      }
    }
    if (url.pathname !== '/mcp' && url.pathname !== '/') {
      res.writeHead(404).end();
      return;
    }
    if (req.method !== 'POST') { res.writeHead(405).end(); return; }

    let raw = '';
    for await (const chunk of req) raw += chunk;
    let msg;
    try { msg = JSON.parse(raw); } catch {
      res.writeHead(400, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'parse error' } }));
      return;
    }

    const press = (m) => handle(m);
    const out = Array.isArray(msg) ? (await Promise.all(msg.map(press))).filter(Boolean) : await press(msg);

    if (!out) { res.writeHead(202).end(); return; }
    res.writeHead(200, {
      'Content-Type': 'application/json',
      'MCP-Protocol-Version': '2024-11-05',
      'Access-Control-Allow-Origin': '*',
      'Access-Control-Allow-Headers': '*'
    });
    res.end(JSON.stringify(out));
  });
  server.listen(PORT, () => console.log(`[mcp-drive] http://0.0.0.0:${PORT}/mcp  repo=${REPO}:${BRANCH}`));
}

const args = process.argv.slice(2);
if (args[0] === '--http') startHttp();
else startStdio();

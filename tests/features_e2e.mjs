// E2E dos recursos novos (contorno, sombra, formas, texto, fundo):
// serve o site por HTTP local (a foto real de teste e o IndexedDB
// precisam de origem real), abre tests/features_harness.html no
// Chromium headless via CDP e confere cada verificação.
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { dirname, join, extname } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = dirname(HERE);
const BIN = join(process.env.HOME,
  ".cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell");
const PORT = 9357;
const HTTP = 8938;

const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css",
  ".webp": "image/webp", ".png": "image/png", ".xml": "text/xml", ".txt": "text/plain",
  ".json": "application/json", ".webmanifest": "application/manifest+json" };
const server = createServer(async (req, res) => {
  try {
    let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
    if (p.endsWith("/")) p += "index.html";
    const data = await readFile(join(ROOT, p));
    res.writeHead(200, { "content-type": MIME[extname(p)] || "application/octet-stream" });
    res.end(data);
  } catch { res.writeHead(404); res.end("nf"); }
});
await new Promise(r => server.listen(HTTP, "127.0.0.1", r));

const chrome = spawn(BIN, ["--headless", "--disable-gpu", "--no-sandbox",
  `--remote-debugging-port=${PORT}`, "about:blank"], { stdio: "ignore" });

async function wsUrl() {
  for (let i = 0; i < 50; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${PORT}/json/version`);
      const j = await r.json();
      if (j.webSocketDebuggerUrl) return j.webSocketDebuggerUrl;
    } catch { /* ainda subindo */ }
    await new Promise(r => setTimeout(r, 200));
  }
  throw new Error("Chromium não abriu a porta de depuração");
}

let msgId = 0;
let sessionId = null;
const pending = new Map();
const ws = new WebSocket(await wsUrl());
ws.addEventListener("message", ev => {
  const m = JSON.parse(ev.data);
  if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); }
});
await new Promise(r => ws.addEventListener("open", r, { once: true }));
function send(method, params = {}) {
  return new Promise(resolve => {
    const id = ++msgId;
    pending.set(id, resolve);
    const msg = { id, method, params };
    if (sessionId) msg.sessionId = sessionId;
    ws.send(JSON.stringify(msg));
  });
}

try {
  const t = await send("Target.createTarget", { url: "about:blank" });
  const att = await send("Target.attachToTarget", { targetId: t.result.targetId, flatten: true });
  sessionId = att.result.sessionId;
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Page.navigate", { url: `http://127.0.0.1:${HTTP}/tests/features_harness.html` });
  let text = "";
  for (let i = 0; i < 100; i++) {
    await new Promise(r => setTimeout(r, 300));
    const res = await send("Runtime.evaluate", {
      expression: "document.getElementById('result')?.textContent || ''",
      returnByValue: true
    });
    text = res.result?.result?.value || "";
    if (text.startsWith("RESULT {")) break;
  }
  if (!text.startsWith("RESULT {")) throw new Error("harness não terminou: " + text);
  const out = JSON.parse(text.slice("RESULT ".length));
  for (const s of out.steps) console.log((s.ok ? "  ok  " : "FAIL  ") + s.name + (s.extra ? " (" + s.extra + ")" : ""));
  if (out.error) { console.error("erro no harness:", out.error); process.exit(1); }
  const bad = out.steps.filter(s => !s.ok);
  if (bad.length || !out.done) { console.error("FEATURES E2E FALHOU: " + bad.map(b => b.name).join(", ")); process.exit(1); }
  console.log(`features e2e OK: ${out.steps.length} verificações (contorno, sombra, texto, formas, fundo, rascunhos)`);
} finally {
  ws.close();
  chrome.kill();
  server.close();
}

// E2E dos rascunhos: serve o site por HTTP local (IndexedDB precisa de
// origem real), salva um rascunho via FigDrafts, RECARREGA em outra página
// (harness #load) e confere a restauração; depois abre a página real
// /criar/ e confere que o criador restaura o pacote, mostra a área
// "Meus rascunhos" e apaga tudo pelo botão.
import { spawn } from "node:child_process";
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { dirname, join, extname } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = dirname(HERE);
const BIN = join(process.env.HOME,
  ".cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell");
const PORT = 9356;
const HTTP = 8937;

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
async function evalJs(expression) {
  const res = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (res.result?.exceptionDetails) throw new Error(JSON.stringify(res.result.exceptionDetails));
  return res.result?.result?.value;
}
async function nav(url) { await send("Page.navigate", { url }); }
async function waitResult() {
  for (let i = 0; i < 100; i++) {
    await new Promise(r => setTimeout(r, 300));
    const text = await evalJs("document.getElementById('result')?.textContent || ''");
    if (text.startsWith("RESULT {")) return JSON.parse(text.slice("RESULT ".length));
  }
  throw new Error("harness não terminou");
}
function report(label, out) {
  for (const s of out.steps) console.log((s.ok ? "  ok  " : "FAIL  ") + label + ": " + s.name + (s.extra ? " (" + s.extra + ")" : ""));
  if (out.error) { console.error("erro no harness:", out.error); process.exit(1); }
  const bad = out.steps.filter(s => !s.ok);
  if (bad.length || !out.done) { console.error("FALHOU: " + bad.map(b => b.name).join(", ")); process.exit(1); }
  return out.steps.length;
}

let total = 0;
try {
  const t = await send("Target.createTarget", { url: "about:blank" });
  const att = await send("Target.attachToTarget", { targetId: t.result.targetId, flatten: true });
  sessionId = att.result.sessionId;
  await send("Page.enable");
  await send("Runtime.enable");

  // 1) salvar rascunho
  await nav(`http://127.0.0.1:${HTTP}/tests/drafts_harness.html#save`);
  total += report("save", await waitResult());

  // 2) nova navegação (nova "visita"): restaurar — query diferente força
  // o recarregamento completo (só mudar o #hash seria navegação interna)
  await nav(`http://127.0.0.1:${HTTP}/tests/drafts_harness.html?visita=2#load`);
  total += report("load", await waitResult());

  // 3) página real do criador: restaura pacote + área de rascunhos visível
  await nav(`http://127.0.0.1:${HTTP}/criar/`);
  let okCriar = false;
  for (let i = 0; i < 40 && !okCriar; i++) {
    await new Promise(r => setTimeout(r, 300));
    okCriar = await evalJs(`(() => {
      const c = document.getElementById('pacote-contagem')?.textContent || '';
      const box = document.getElementById('rascunhos');
      const nome = document.getElementById('nome-pacote')?.value || '';
      return c.includes('2 figurinhas') && box && !box.hidden && nome === 'Pacote Teste';
    })()`);
  }
  console.log((okCriar ? "  ok  " : "FAIL  ") + "criar: pacote restaurado na página real (contagem + rascunhos visíveis + nome)");
  if (!okCriar) { console.error("FALHOU: restauração na página /criar/"); process.exit(1); }
  total++;

  // 4) apagar rascunhos pelo botão da página real
  await evalJs("document.getElementById('apagar-rascunhos').click()");
  let okApagar = false;
  for (let i = 0; i < 40 && !okApagar; i++) {
    await new Promise(r => setTimeout(r, 300));
    okApagar = await evalJs(`(() => {
      const c = document.getElementById('pacote-contagem')?.textContent || '';
      const box = document.getElementById('rascunhos');
      return c.includes('está vazio') && box && box.hidden;
    })()`);
  }
  console.log((okApagar ? "  ok  " : "FAIL  ") + "criar: botão Apagar rascunhos esvazia o pacote e esconde a área");
  if (!okApagar) { console.error("FALHOU: apagar rascunhos"); process.exit(1); }
  total++;

  // 5) confirmar que o IndexedDB ficou vazio
  await nav(`http://127.0.0.1:${HTTP}/tests/drafts_harness.html#clear`);
  total += report("clear", await waitResult());

  console.log(`drafts e2e OK: ${total} verificações de salvar/restaurar/apagar rascunhos`);
} finally {
  ws.close();
  chrome.kill();
  server.close();
}

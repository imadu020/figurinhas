// E2E do criador: dirige o Chromium headless via CDP (WebSocket nativo do
// Node), abre tests/harness.html e espera o resultado do pipeline
// (foto sintética -> 4 modos -> WebP <=100KB -> ZIP -> transparência).
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
const BIN = join(process.env.HOME,
  ".cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell");
const PORT = 9355;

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
  const targetId = t.result.targetId;
  const att = await send("Target.attachToTarget", { targetId, flatten: true });
  sessionId = att.result.sessionId;
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Page.navigate", { url: "file://" + join(HERE, "harness.html") });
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
  if (bad.length || !out.done) { console.error("E2E FALHOU: " + bad.map(b => b.name).join(", ")); process.exit(1); }
  console.log(`e2e OK: ${out.steps.length} verificações do pipeline do criador`);
} finally {
  ws.close();
  chrome.kill();
}

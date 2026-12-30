// The front page's "Look around" cards: a picture of each page's best part, to docs/assets/see/<name>-<light|dark>.webp.
// Each is a tall crop (560 x 900 CSS px at 1.5x), so the card can pan down it on hover.
// It also notes each page's sha1 in docs/assets/see/sources.json; scripts/build_docs.py --live compares those hashes
// and warns when a page changed after its picture was taken.
//
// Run, after `python scripts/build_docs.py --live`, from anywhere:
//   node scripts/previews.mjs [name ...]      (no names: every card; names are the first column of SHOTS)
//   node scripts/previews.mjs still           a picture of the film and of each window, for browsers that don't play them, to site/img
// Needs Node 22+ (global fetch and WebSocket) and Google Chrome. Set CHROME_PATH to use another Chrome or Chromium.
// Then run the build again: the warning should be gone.
import { spawn } from "node:child_process";
import { writeFileSync, readFileSync, existsSync } from "node:fs";
import { createHash } from "node:crypto";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const D = fileURLToPath(new URL("../docs/", import.meta.url));
const CHROME_DEFAULT = process.platform === "win32" ? "C:/Program Files/Google/Chrome/Application/chrome.exe"
  : process.platform === "darwin" ? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" : "google-chrome";
const chrome = process.env.CHROME_PATH || CHROME_DEFAULT;
// [name, page, the element whose top left corner the picture starts at, crop height (default H)]
const SHOTS = [
  ["superintendent", "raw/commission-board.html", "body"],
  ["guides", "guides/one-job-by-hand.html", ".dh"],
  ["atlas", "raw/atlas.html", "body", 740],
  ["reference", "reference/files.html", ".p-folders"],
];
const W = 560, H = 900, SCALE = 1.5;
const only = process.argv.slice(2);
for (const n of only) if (n !== "still" && !SHOTS.some(([name]) => name === n)) throw new Error("previews: no card called " + n);
const port = 9600 + Math.floor(Math.random() * 90);
const proc = spawn(chrome, ["--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--hide-scrollbars", `--remote-debugging-port=${port}`, "--user-data-dir=" + join(tmpdir(), "prev-" + port), "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let target; for (let i = 0; i < 50 && !target; i++) { await sleep(200); try { target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find((t) => t.type === "page"); } catch {} }
if (!target) { proc.kill(); throw new Error(`previews: Chrome did not start (${chrome}); set CHROME_PATH`); }
const ws = new WebSocket(target.webSocketDebuggerUrl); await new Promise((r) => ws.addEventListener("open", r));
let id = 0; const wait = {}; ws.addEventListener("message", (e) => { const m = JSON.parse(e.data); if (m.id && wait[m.id]) { wait[m.id](m); delete wait[m.id]; } });
const send = (method, params = {}) => new Promise((r) => { const i = ++id; wait[i] = r; ws.send(JSON.stringify({ id: i, method, params })); });
if (only.includes("still")) {
  await send("Emulation.setDeviceMetricsOverride", { width: 1440, height: 900, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: pathToFileURL(D + "index.html").href }); await sleep(4000);
  const { result: { result: { value: at } } } = await send("Runtime.evaluate", { returnByValue: true, expression: `(()=>{const b=document.getElementById("ln-box");b.scrollIntoView();document.head.appendChild(document.createElement("style")).textContent=".ln-l,.ln-cap{display:none!important}";b.lineAt(20.9);const r=b.getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:r.width,height:r.height}})()` });
  await sleep(600);
  const r = await send("Page.captureScreenshot", { format: "webp", quality: 74, captureBeyondViewport: true, clip: { ...at, scale: 1200 / at.width } });
  writeFileSync(fileURLToPath(new URL("../site/img/run-still.webp", import.meta.url)), Buffer.from(r.result.data, "base64")); console.log("still of the film");
  for (const [k, color] of ["night", "yellow", "blue", "green"].entries()) {
    const { result: { result: { value: at } } } = await send("Runtime.evaluate", { returnByValue: true, expression: `(()=>{document.head.appendChild(document.createElement("style")).textContent=".wn{transform:none!important}.wn-say,.wn-glass::after{display:none!important}";document.getElementById("hoard").show(${k});const b=document.querySelectorAll(".wn-glass")[${k}],r=b.getBoundingClientRect();return {x:r.x+scrollX,y:r.y+scrollY,width:b.clientWidth,height:b.clientHeight}})()` });
    await sleep(500);
    const r = await send("Page.captureScreenshot", { format: "webp", quality: 72, captureBeyondViewport: true, clip: { ...at, scale: 920 / at.width } });
    writeFileSync(fileURLToPath(new URL(`../site/img/window-${color}.webp`, import.meta.url)), Buffer.from(r.result.data, "base64")); console.log("still of the window", color);
  }
}
for (const theme of ["light", "dark"]) for (const [name, page, from, h] of SHOTS) {
  if (only.length && !only.includes(name)) continue;
  await send("Emulation.setDeviceMetricsOverride", { width: 1400, height: 1100, deviceScaleFactor: 1, mobile: false });
  await send("Page.navigate", { url: pathToFileURL(D + page).href }); await sleep(2200);
  await send("Runtime.evaluate", { expression: `try{localStorage.setItem("foreman-theme","${theme}");localStorage.setItem("to-welcome","1")}catch(e){};var wl=document.querySelector(".welcome");wl&&wl.remove();document.documentElement.setAttribute("data-theme","${theme}")` });
  await sleep(900);
  const { result: { result: { value: at } } } = await send("Runtime.evaluate", { returnByValue: true, expression: `(()=>{const r=document.querySelector(${JSON.stringify(from)}).getBoundingClientRect(),m=${from === "body" ? 0 : 26};return {x:Math.max(0,r.x+scrollX-m),y:Math.max(0,r.y+scrollY-m)}})()` });
  const r = await send("Page.captureScreenshot", { format: "webp", quality: 70, captureBeyondViewport: true, clip: { ...at, width: W, height: h || H, scale: SCALE } });
  writeFileSync(D + `assets/see/${name}-${theme}.webp`, Buffer.from(r.result.data, "base64"));
  console.log(name, theme);
}
// record each page's hash, keeping the ones not re-shot this run
const manPath = D + "assets/see/sources.json";
const was = existsSync(manPath) ? JSON.parse(readFileSync(manPath, "utf8")) : {}, man = Object.fromEntries(SHOTS.filter(([, p]) => was[p]).map(([, p]) => [p, was[p]]));
for (const [name, page] of SHOTS) if (!only.length || only.includes(name)) man[page] = createHash("sha1").update(readFileSync(D + page)).digest("hex");
writeFileSync(manPath, JSON.stringify(man, null, 1) + "\n");
ws.close(); proc.kill();

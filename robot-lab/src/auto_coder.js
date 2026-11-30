<script>
(() => {
"use strict";
const ENGINE = @@ENGINE@@, MAZE = @@MAZE@@;
const $ = (id) => document.getElementById(id);
const st = { img: null, ready: false, L: 0, results: [], pick: null, frames: [], code: "", busy: false, raf: 0, white: false };
let E = null, V = null, ME = null, M = null, tt = 0;
const toast = (m) => { const t = $("toast"); t.textContent = m; t.hidden = false; clearTimeout(tt); tt = setTimeout(() => { t.hidden = true; }, 3000); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const frame = (id, html, cb) => new Promise((res) => { const f = $(id); f.addEventListener("load", () => { cb(f.contentWindow); res(); }, { once: true }); f.srcdoc = html; });
let lineReady = null, mazeReady = null;
const lineEngine = () => lineReady || (lineReady = frame("engine", ENGINE, (w) => { E = w; V = w.__viper; }));
const mazeEngine = () => mazeReady || (mazeReady = frame("mengine", MAZE, (w) => { ME = w; M = w.__maze; }));
const isMaze = () => $("robot").value[0] === "m";
const SENS = { viper: [16, 8, 4], pro: [5, 3, 4, 6, 7, 8, 2, 1], spike: [2, 3, 4, 1], spikecam: [2] };
// settings to try: [speed, KP, KD, extra]
const GRID = {
  viper: { names: ["speed", "Kp", "Kd", "lost turn"], v: [[140, 180, 215, 245], [0.06, 0.1, 0.16], [0.5, 0.9, 1.5], [60, 120]] },
  pro: { names: ["speed", "KP", "KD"], v: [[80, 110, 140, 175, 210], [20, 40, 70], [80, 160, 300], [0]] },
  spike: { names: ["mm/s", "KP", "KD"], v: [[100, 150, 200, 260, 320], [0.8, 1.6, 2.6], [3, 6, 12], [0]] },
  spikecam: { names: ["mm/s", "KP"], v: [[100, 150, 200, 260, 320], [0.6, 1.1, 1.8], [0], [0]] },
  mpro: { names: ["PWM", "KP", "KD"], v: [[110, 140, 170, 200, 230, 255], [3, 6, 10], [0, 3], [0]] },
  mspike: { names: ["mm/s", "KP", "turn °/s"], v: [[150, 220, 300, 380, 460], [0.8, 1.5, 2.5], [0], [180, 300]] },
};
const viperSketch = (p, t) => `#include <LINEAVIPER_X16.h>
// Made by Auto Coder (MR.D SIMULATOR LEGSCI): ${t ? t.toFixed(2) + " s" : "-"} lap in the sim on your track.
const int SPEED = ${p[0]};      // PWM on straights
const float KP = ${p[1]};       // steering
const float KD = ${p[2]};       // damping

void setup() {
    robotSetup();
    waitForOK();

    // Put YOUR robot's numbers here (printSensorValues())
    setCalibrationValues(
        123, 55, 54, 54, 55, 51, 52, 55, 54, 51, 52, 54, 76, 56, 63, 66,  // Min
        894, 863, 865, 849, 843, 827, 835, 841, 822, 802, 814, 809, 1006, 814, 841, 832 // Max
    );

    // line lost in a sharp turn: spin back toward it (inner wheel reverses)
    setTurnSpeedLeft(${-p[3]}, ${Math.min(255, p[3] + 110)}, 50);
    setTurnSpeedRight(${Math.min(255, p[3] + 110)}, ${-p[3]}, 50);

    trackLineColor(${st.white ? 1 : 0});
}

void loop() {
    pidControl(SPEED, KP, KD);
}
`;
function lineCode(p, t) {
  const r = $("robot").value;
  if (r === "viper") return viperSketch(p, t);
  let c = st.base.replace(/(SPEED = )\d+/, "$1" + p[0]).replace(/(const float KP = )[\d.]+, KD = [\d.]+/, "$1" + p[1] + ", KD = " + p[2])
    .replace(/^(KP, KD = )[\d.]+, [\d.]+/m, "$1" + p[1] + ", " + p[2]).replace(/^(KP = )[\d.]+/m, "$1" + p[1]);
  const head = r === "pro" ? "// " : "# ";
  return head + "Made by Auto Coder (MR.D SIMULATOR LEGSCI): " + (t ? t.toFixed(2) + " s" : "-") + " lap in the sim on your track.\n" + c;
}
function robotUI() {
  const r = $("robot").value, maze = isMaze();
  document.querySelectorAll("[data-k]").forEach((el) => { el.hidden = (el.dataset.k === "maze") !== maze; });
  if (!maze) { const cur = $("nS").value; $("nS").innerHTML = SENS[r].slice().sort((a, b) => a - b).map((n) => "<option>" + n + "</option>").join(""); $("nS").value = SENS[r].includes(+cur) ? cur : SENS[r][0]; $("nS").disabled = r === "spikecam"; }
  $("vmax").value = { viper: 1200, pro: 600, spike: 480, spikecam: 480 }[r] || $("vmax").value;
  $("codeTitle").textContent = { viper: "Viper sketch", pro: "Arduino sketch (MOTION 2350 Pro)", spike: "Pybricks program (SPIKE Prime)", spikecam: "Pybricks program (SPIKE + HuskyLens)", mpro: "Arduino maze sketch (MOTION 2350 Pro)", mspike: "Pybricks maze program (SPIKE Prime)" }[r];
  $("codeHint").innerHTML = { viper: "Put your own robot's numbers in <code>setCalibrationValues</code> (run <code>printSensorValues()</code>).",
    pro: "Check the sensor and motor pins at the top. Press GP20 to start.", spike: "Check <code>BLACK, WHITE</code> with your sensors on the real mat.",
    spikecam: "Teach the HuskyLens the line first (Line Tracking, press learn on the line).", mpro: "Tune MS_PER_CELL and MS_PER_90 with TEST_MODE 1 and 2 on the real robot.",
    mspike: "Run once with CALIBRATE = True to check the sensors." }[r] + " The sim time is a guide: start a little slower on the real robot if it overshoots.";
  st.ready = false; st.results = []; $("rows").innerHTML = ""; $("stats").innerHTML = ""; $("genBtn").disabled = true; $("playBtn").disabled = true;
  if (st.img) loadImg(st.img);
}
function setLine() {
  const d = E.document, set = (id, v) => { const el = d.getElementById(id); if (el.type === "checkbox") el.checked = !!v; else el.value = String(v); el.dispatchEvent(new E.Event("change")); };
  const r = $("robot").value;
  set("bot", r === "spikecam" ? "spike" : r); if (r === "viper") set("look", "chassis");
  set("nS", $("nS").value); set("cam", r === "spikecam"); set("brush", $("lw").value); set("matW", $("matW").value); set("vmax", $("vmax").value); set("tlim", 90);
  st.base = V.exampleFor();
}
function setMaze() {
  const d = ME.document, r = $("robot").value;
  d.querySelector('[data-bot="' + (r === "mpro" ? "pro" : "spike") + '"]').click();
  d.querySelector('input[name="mode"][value="0"]').checked = true;
  d.getElementById("cell").value = $("cell").value; d.getElementById("vmax").value = $("mvmax").value; M.update();
}
async function loadTrack(file) {
  if (!file || !/^image\//.test(file.type)) { toast("Use a JPG or PNG picture."); return; }
  const url = URL.createObjectURL(file), im = new Image(); im.src = url;
  try { await im.decode(); } catch (e) { toast("This picture could not be opened."); return; }
  URL.revokeObjectURL(url); await loadImg(im);
}
async function loadImg(im) {
  st.img = im; st.results = []; st.pick = null; st.frames = []; $("rows").innerHTML = ""; $("stats").innerHTML = "";
  $("status").textContent = "Reading the picture…";
  if (isMaze()) {
    await mazeEngine(); setMaze(); M.setImage(im); M.update();
    const S = M.S; st.ready = S.C >= 2;
    $("status").textContent = "Maze ready: " + S.C + " × " + S.R + " cells of " + ME.document.getElementById("cell").value + " mm. Press Generate code.";
  } else {
    await lineEngine(); setLine(); V.processTrack(im); await sleep(900); V.S.frames = [];
    const t = V.track(); let n = 0; for (const v of t.gray) if (v < 128) n++;
    st.white = V.S.bgDark > 0.5; if (st.white) n = t.gray.length - n;
    st.L = n * 4 / (+$("lw").value || 20); st.ready = true;
    $("status").textContent = "Track ready: " + (t.MW / 1000).toFixed(2) + " × " + (t.MH / 1000).toFixed(2) + " m, line about " + (st.L / 1000).toFixed(1) + " m long. Press Generate code.";
  }
  $("genBtn").disabled = !st.ready; $("playBtn").disabled = true; drawView();
}
function trial(p) {
  if (isMaze()) {
    const d = ME.document, r = $("robot").value, set = (id, v) => { d.getElementById(id).value = v; };
    if (r === "mpro") { set("spd", p[0]); set("kp", p[1]); set("kd", p[2]); } else { set("vs", p[0]); set("kps", p[1]); set("vt", p[3]); }
    M.S.manualCal = false; M.update(); const o = M.simulate(true), m = /([\d.]+) s total/.exec(o.result.msg);
    return { ok: !!o.result.ok, t: o.result.ok && m ? +m[1] : Infinity, p, frames: o.frames, maps: o.maps, code: M.genCode(), dist: 0 };
  }
  E.document.getElementById("code").value = lineCode(p);
  V.S.frames = []; V.runSketch(); E.cancelAnimationFrame(V.S.raf); V.S.playing = false;
  const r = V.S.result, m = r && /Lap done in ([\d.]+)|Finished in ([\d.]+)/.exec(r.msg), F = V.S.frames;
  let dist = 0; for (let i = 1; i < F.length; i++) dist += Math.hypot(F[i].x - F[i - 1].x, F[i].y - F[i - 1].y);
  const ok = !!m && dist > 0.9 * st.L;
  return { ok, t: ok ? +(m[1] || m[2]) : Infinity, p, dist, frames: F };
}
const combos = (v) => { const o = []; for (const a of v[0]) for (const b of v[1]) for (const c of v[2]) for (const d of v[3]) o.push([a, b, c, d]); return o; };
async function generate() {
  if (st.busy || !st.ready) return;
  st.busy = true; $("genBtn").disabled = true; const r = $("robot").value, G = GRID[r], seen = new Map(), maze = isMaze();
  if (maze) setMaze(); else setLine();
  const coarse = combos(G.v), fineN = maze ? 0 : 54;
  const run = async (list, from, total) => {
    for (let i = 0; i < list.length; i++) {
      const k = list[i].join(","); if (!seen.has(k)) seen.set(k, trial(list[i]));
      if (i % 2 === 1) { $("bar").style.width = Math.round((from + i + 1) / total * 100) + "%"; $("status").textContent = "Test-driving setting " + (from + i + 1) + " of " + total + "…"; await sleep(0); }
    }
  };
  await run(coarse, 0, coarse.length + fineN);
  const okc = [...seen.values()].filter((q) => q.ok).sort((a, b) => a.t - b.t);
  if (okc.length && !maze) {
    const b = okc[0].p, fine = [], lim = r === "viper" || r === "pro" ? 255 : 600;
    for (const a of [b[0] * 0.92, b[0], b[0] * 1.08]) for (const k of [b[1] * 0.8, b[1], b[1] * 1.2]) for (const d of [b[2] * 0.7, b[2], b[2] * 1.3]) for (const e of r === "viper" ? [b[3], Math.min(200, b[3] + 40)] : [0])
      fine.push([Math.min(lim, Math.round(a)), +k.toFixed(3), +d.toFixed(2), e]);
    await run(fine, coarse.length, coarse.length + fine.length);
  }
  const all = [...seen.values()], ok = all.filter((q) => q.ok);
  for (const q of ok) {
    const near = all.filter((o) => o !== q && o.p.every((v, i) => Math.abs(v - q.p[i]) <= Math.max(0.36 * Math.abs(q.p[i]), 1e-9)));
    q.margin = near.length ? near.filter((o) => o.ok).length / near.length : 0;
  }
  st.results = ok.sort((a, b) => a.t - b.t).slice(0, 12);
  $("bar").style.width = "100%"; st.busy = false; $("genBtn").disabled = false;
  if (!st.results.length) { $("status").textContent = "No setting finished. Check the picture, the line width or cell size, or lower the top speed."; $("code").textContent = "Nothing finished."; return; }
  choose(null);
  $("status").textContent = "Done: " + all.length + " settings tried, " + ok.length + " finished.";
}
function choose(q) {
  if (!q) {
    const goal = document.querySelector('input[name="goal"]:checked').value;
    q = goal === "safe" ? (st.results.filter((o) => o.margin >= 0.6)[0] || st.results.slice().sort((a, b) => b.margin - a.margin)[0]) : st.results[0];
  }
  const G = GRID[$("robot").value], txt = (o) => G.names.map((n, i) => n + " " + o.p[i]).join(" · ");
  st.pick = q; st.frames = q.frames;
  st.code = isMaze() ? q.code : lineCode(q.p, q.t);
  $("code").textContent = st.code; ["copyBtn", "dlBtn", "playBtn"].forEach((id) => { $(id).disabled = false; });
  $("rows").innerHTML = st.results.map((o, i) => '<tr data-i="' + i + '"' + (o === q ? ' class="sel"' : "") + "><td>" + (i + 1) + "</td><td>" + o.t.toFixed(2) + '</td><td style="text-align:left">' + txt(o) + "</td><td>" + Math.round(o.margin * 100) + "%</td></tr>").join("");
  $("stats").innerHTML = [[isMaze() ? "To the goal" : "Lap", q.t.toFixed(2) + " s"], ...G.names.map((n, i) => [n, q.p[i]]), ["Margin", Math.round(q.margin * 100) + "%"]]
    .map(([a, b]) => '<div class="chip"><b>' + b + "</b><span>" + a + "</span></div>").join("");
  drawView(st.frames.length - 1);
}
function drawView(upto) {
  const cv = $("view"); cv.hidden = false; $("dropHint").hidden = true;
  if (isMaze()) {
    if (!M) return;
    const S = M.S; S.frames = upto != null && st.pick ? st.pick.frames : []; S.maps = st.pick ? st.pick.maps : []; S.idx = upto || 0; M.draw();
    const src = ME.document.getElementById("board"); cv.width = src.width; cv.height = src.height; cv.getContext("2d").drawImage(src, 0, 0); return;
  }
  if (!V) return;
  const t = V.track(), w = t.w, h = t.gray.length / t.w; cv.width = w; cv.height = h;
  const x = cv.getContext("2d"), id = x.createImageData(w, h);
  for (let i = 0, j = 0; i < t.gray.length; i++, j += 4) { const v = t.gray[i] < 128 ? 30 : 236; id.data[j] = id.data[j + 1] = id.data[j + 2] = v; id.data[j + 3] = 255; }
  x.putImageData(id, 0, 0);
  const k = w / t.MW, s = V.S.start, F = st.frames;
  if (F.length && upto != null) {
    x.strokeStyle = "#D4261C"; x.lineWidth = Math.max(2, w / 300); x.beginPath();
    for (let i = 0; i <= upto; i++) i ? x.lineTo(F[i].x * k, F[i].y * k) : x.moveTo(F[i].x * k, F[i].y * k); x.stroke();
    const f = F[upto]; dot(x, f.x * k, f.y * k, f.th, w);
  } else dot(x, s.x * k, s.y * k, s.th, w);
}
function dot(x, px, py, th, w) {
  const r = Math.max(6, w / 90); x.fillStyle = "#E9B44C"; x.beginPath(); x.arc(px, py, r, 0, 7); x.fill();
  x.strokeStyle = "#E9B44C"; x.lineWidth = Math.max(2, w / 300); x.beginPath(); x.moveTo(px, py); x.lineTo(px + Math.cos(th) * r * 2.5, py + Math.sin(th) * r * 2.5); x.stroke();
}
function replay() {
  if (!st.frames.length) return; cancelAnimationFrame(st.raf);
  let i = 0, last = performance.now(); const sp = isMaze() ? 4 : 2, per = isMaze() ? 20 : 10;
  const tick = (now) => { i += (now - last) / per * sp; last = now; const n = Math.min(st.frames.length - 1, Math.floor(i)); drawView(n); if (n < st.frames.length - 1) st.raf = requestAnimationFrame(tick); };
  st.raf = requestAnimationFrame(tick);
}
$("file").addEventListener("change", (e) => { loadTrack(e.target.files[0]); e.target.value = ""; });
const dz = $("drop");
dz.addEventListener("dragover", (e) => { e.preventDefault(); dz.classList.add("over"); });
dz.addEventListener("dragleave", () => dz.classList.remove("over"));
dz.addEventListener("drop", (e) => { e.preventDefault(); dz.classList.remove("over"); loadTrack(e.dataTransfer.files[0]); });
$("genBtn").addEventListener("click", generate);
$("playBtn").addEventListener("click", replay);
$("robot").addEventListener("change", robotUI);
document.querySelectorAll('input[name="goal"]').forEach((el) => el.addEventListener("change", () => { if (st.results.length) choose(null); }));
$("rows").addEventListener("click", (e) => { const tr = e.target.closest("tr"); if (tr) choose(st.results[+tr.dataset.i]); });
["nS", "lw", "matW", "vmax", "cell", "mvmax"].forEach((id) => $(id).addEventListener("change", () => { if (st.img && !st.busy) loadImg(st.img); }));
let downloads = null; const inClaude = !!(window.claude && typeof window.claude.use === "function");
if (inClaude) window.claude.use("downloads").then((d) => { downloads = d; }).catch(() => { downloads = null; });
$("dlBtn").addEventListener("click", () => {
  const ext = /spike/.test($("robot").value) ? ".py" : ".ino", name = "auto_coder" + ext;
  if (inClaude) { if (!downloads) { toast("Saving is not available here. Use Copy code."); return; }
    downloads.save({ filename: "auto_coder.txt", data: st.code }).then(() => toast("Saved auto_coder.txt: rename it to " + name)).catch(() => toast("Not saved.")); return; }
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([st.code], { type: "text/plain" })); a.download = name; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 3000); toast("Downloaded " + name);
});
$("copyBtn").addEventListener("click", () => { if (navigator.clipboard) navigator.clipboard.writeText(st.code).then(() => toast("Copied.")).catch(() => toast("Select the code and press Ctrl+C.")); });
window.__auto = { st, generate, choose, loadImg };
robotUI();
})();
</script>

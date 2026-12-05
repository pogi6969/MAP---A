"""Makes robot-lab/src/line_sim.src.html from linea-viper-sim/viper_sim.html: three robots (LineaViper, MOTION 2350 Pro, SPIKE Prime),
sensor count per robot, HuskyLens on SPIKE, Arduino and Pybricks code in the sim, robot dragging, mat auto-crop."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
s = open(os.path.join(ROOT, 'linea-viper-sim/viper_sim.html'), encoding='utf-8').read()

def rep(a, b):
    global s
    assert s.count(a) == 1, 'not found once: ' + a[:70]
    s = s.replace(a, b)

rep('<title>Linea Viper Sim</title>', '<title>Robot Line Sim</title>')
rep('<h1>Linea Viper Sim</h1>\n  <p>Write the same Viper sketch you upload to the real robot, run it on a virtual Linea Viper (4, 8 or 16 sensors), and see if it finishes the track.</p>',
    '<h1>Robot Line Sim</h1>\n  <p>Pick the robot (LineaViper, MOTION 2350 Pro or SPIKE Prime) and its sensors in the Robot tab, write the same code you upload to the real robot, and see if it finishes the track. Drag the robot to place it, drag the yellow dot to turn it.</p>')
rep('select,input[type=number]{', 'select,input[type=number],input[type=text]{')
rep('value="20" style="width:70px"></label>',
    'value="20" style="width:70px"></label>\n      <label class="f" for="matW" title="Real width of the uploaded mat in mm. 0 = work it out from the line width.">Mat width mm<input id="matW" type="number" min="0" max="8000" value="0" style="width:80px"></label>\n'
    '      <label class="f" for="autoAdj" title="Find the mat in a photo, straighten it and cut off the table around it">Auto-adjust<input id="autoAdj" type="checkbox" checked></label>')
rep('''        <label class="f" for="look">Robot look<select id="look"><option value="chassis" selected>MR.D LineaViper X16 chassis</option><option value="simple">Simple</option></select></label>
        <label class="f" for="nS">Sensor board<select id="nS"><option value="4">Linea Viper X4</option><option value="8">Linea Viper X8</option><option value="16" selected>Linea Viper X16</option></select></label>''',
'''        <label class="f" for="bot">Robot<select id="bot"><option value="viper">LineaViper (Viper sketch)</option><option value="pro">MOTION 2350 Pro (Arduino)</option><option value="spike">SPIKE Prime (Pybricks)</option></select></label>
        <label class="f" for="look" data-bots="viper">Robot look<select id="look"><option value="chassis" selected>MR.D LineaViper X16 chassis</option><option value="simple">Simple</option></select></label>
        <label class="f" for="nS">Line sensors<select id="nS"><option value="16">16</option></select></label>
        <label class="f" for="pins" data-bots="pro spike">Sensor pins / ports, left to right<input id="pins" type="text"></label>
        <label class="f" for="mpins" data-bots="pro spike">Motors: M1A,M1B,M2A,M2B pins / left,right ports<input id="mpins" type="text"></label>
        <label class="f" for="cam" data-bots="spike">HuskyLens (line tracking)<input id="cam" type="checkbox"></label>
        <label class="f" for="camPort" data-bots="spike">HuskyLens port<input id="camPort" type="text" value="F"></label>''')
rep('<p class="hint">The MR.D chassis look', '<p class="hint" id="robotHint">The MR.D chassis look')
rep('<span class="hint">Same code as the real robot. <code>#include &lt;LINEAVIPER_X16.h&gt;</code> is fine here.</span>', '<span class="hint" id="codeHint"></span>')
a = s.index('<div data-panel="help" hidden>'); b = s.index('</section>', a)
old = s[a:b]
ul = old[old.index('<ul class="api">'):old.index('</ul>') + 5]
s = s[:a] + '''<div data-panel="help" hidden>
      <div data-bots="viper"><p class="hint">Commands the sim understands (same names as the Linea Viper sketch):</p>
      ''' + ul + '''</div>
      <div data-bots="pro"><p class="hint">MOTION 2350 Pro, Arduino (Earle Philhower RP2040/RP2350 core). The sim understands:</p><ul class="api">
        <li><code>digitalRead(pin)</code> line sensor: HIGH (1) on the black line. <code>analogRead(pin)</code> 0..1023, high on black.</li>
        <li><code>analogWrite(pin, 0..255)</code> on the motor pins (M1A/M1B left motor, M2A/M2B right motor). <code>digitalWrite(pin, HIGH)</code> = full speed.</li>
        <li><code>delay(ms)</code> <code>millis()</code> <code>Serial.print()</code> <code>Serial.println()</code> <code>constrain()</code> <code>map()</code>. Button GP20 reads LOW (pressed) at the start.</li></ul></div>
      <div data-bots="spike"><p class="hint">SPIKE Prime, Pybricks Python. The sim understands:</p><ul class="api">
        <li><code>Motor(Port.A, Direction.COUNTERCLOCKWISE)</code>: <code>run(deg/s)</code> <code>dc(%)</code> <code>stop()</code> <code>angle()</code>. The left motor needs COUNTERCLOCKWISE, like the real robot.</li>
        <li><code>DriveBase(left, right, wheel_diameter, axle_track)</code>: <code>drive(mm/s, deg/s)</code> <code>straight(mm)</code> <code>turn(deg)</code> <code>stop()</code> <code>distance()</code> <code>angle()</code> <code>settings()</code>.</li>
        <li><code>ColorSensor(Port.C)</code>: <code>reflection()</code> 0..100 (low on black) <code>color()</code> <code>ambient()</code>.</li>
        <li><code>HuskyLens(Port.F, 9600, 2)</code> then <code>line_mode()</code>: <code>arrows()</code> gives <code>[(id, x_tail, y_tail, x_head, y_head)]</code> in a 320 × 240 picture. The sim uses its own camera in place of the class.</li>
        <li><code>wait(ms)</code> <code>StopWatch()</code> <code>print()</code>, <code>if/elif/else</code>, <code>while</code>, <code>for … in range()</code>, <code>def</code>, lists. Not in the sim: other classes, list comprehensions, <code>lambda</code>.</li></ul></div>
      <p class="hint">The sim copies how the commands behave as closely as it can; exact speeds and PID response on the real robot will differ a little. Tune on the real track too.</p>
    </div>
  ''' + s[b:]
rep('<script>\n(() => {', '<script type="text/plain" id="huskyClass">@@HUSKYCLASS@@</script>\n<script>\n(() => {')
rep('''  const n = +$("nS").value, num = (id, d) => { const v = parseFloat($(id).value); return Number.isFinite(v) ? v : d; };
  return { n, pitch: num("pitch", 8), ahead: num("ahead", 80), base: num("base", 110), vmax: num("vmax", 1200), tlim: num("tlim", 60) * 1000 };''',
'''  const n = +$("nS").value, num = (id, d) => { const v = parseFloat($(id).value); return Number.isFinite(v) ? v : d; }, bot = $("bot").value;
  const list = (id) => $(id).value.split(/[\\s,;]+/).filter(Boolean).map((q) => q.toUpperCase());
  return { n, bot, pitch: num("pitch", 8), ahead: num("ahead", 80), base: num("base", 110), vmax: num("vmax", 1200), tlim: num("tlim", 60) * 1000,
    pins: list("pins"), mpins: list("mpins"), cam: bot === "spike" && $("cam").checked, camPort: $("camPort").value.trim().toUpperCase() };''')
rep('R.odo += Math.abs(v) / 1000; R.t++;', 'R.odo += Math.abs(v) / 1000; R.sd = (R.sd || 0) + v / 1000; R.dl = (R.dl || 0) + R.vl / 1000; R.dr = (R.dr || 0) + R.vr / 1000; R.t++;')
rep('    if (R.done) throw R.done;', '    if (R.done) { R.done.__sim = true; throw R.done; }')
rep('  R.ticks = 0;\n  return { R, api, step, raw, calib, motor, sensorPos };', '''  const extra = BOT_API[c.bot] ? BOT_API[c.bot]({ R, c, api, step, raw, motor, sensorPos, log, guard }) : null;
  R.ticks = 0;
  return { R, api, step, raw, calib, motor, sensorPos, extra };''')
rep('''function compile(src, sim) {
  const names = Object.keys(sim.api), js = transpile(src);''', '''function compile(src, sim) {
  const names = Object.keys(sim.api);
  if (cfg().bot === "spike") { const f = new Function(...names, pyToJs(src)); return { setup: () => f(...names.map((k) => sim.api[k])), loop: null }; }
  const js = transpile(src);''')
rep('  robot(pose, c, k, fr ? fr.s : null);', '  const live = fr ? fr.s : liveVals(c);\n  robot(pose, c, k, live);')
rep('const vals = fr ? fr.s : new Array(c.n).fill(0);', 'const vals = live;')
rep('''  if ($("look").value === "chassis") {''', '''  if (c.bot === "viper" && $("look").value === "chassis") {''')
rep('''    cx.fillStyle = "rgba(20,26,33,.82)"; cx.fillRect(-45, -half + 8, c.ahead + 20, c.base - 16);''',
    '''    cx.fillStyle = c.bot === "pro" ? "rgba(196,30,22,.88)" : c.bot === "spike" ? "rgba(236,176,0,.92)" : "rgba(20,26,33,.82)"; cx.fillRect(-45, -half + 8, c.ahead + 20, c.base - 16);
    if (c.cam) { cx.fillStyle = "rgba(58,174,234,.18)"; cx.beginPath(); cx.moveTo(c.ahead + 25, -45); cx.lineTo(c.ahead + 135, -100); cx.lineTo(c.ahead + 135, 100); cx.lineTo(c.ahead + 25, 45); cx.closePath(); cx.fill();
      cx.fillStyle = "#111"; cx.fillRect(c.ahead - 22, -20, 18, 40); cx.fillStyle = "#3AAEEA"; cx.beginPath(); cx.arc(c.ahead - 13, 0, 6, 0, 7); cx.fill(); }''')
rep('''    cx.fillStyle = v > 0.5 ? "#FFD23F" : "#eef1f4"; cx.beginPath(); cx.arc(c.ahead, off, 2.4, 0, 7); cx.fill(); }   // sensor 0 = left''',
    '''    cx.fillStyle = v > 0.5 ? "#FFD23F" : "#eef1f4"; cx.beginPath(); cx.arc(c.ahead, off, 2.4, 0, 7); cx.fill(); }   // sensor 0 = left
  if (!S.frames.length) { cx.strokeStyle = "#F2B705"; cx.lineWidth = 2; cx.beginPath(); cx.moveTo(c.ahead + 6, 0); cx.lineTo(c.ahead + 34, 0); cx.stroke();
    cx.fillStyle = "#F2B705"; cx.beginPath(); cx.arc(c.ahead + 34, 0, 8, 0, 7); cx.fill(); }''')
rep('cv.addEventListener("pointerdown", (e) => { if (!S.tool) return;', 'cv.addEventListener("pointerdown", (e) => { if (!S.tool) { robotGrab(e); return; }')
rep('cv.addEventListener("pointermove", (e) => { if (!drag) return;', 'cv.addEventListener("pointermove", (e) => { if (grab) { robotMove(e); return; } if (!drag) return;')
rep('cv.addEventListener("pointerup", () => {', 'cv.addEventListener("pointerup", () => { if (grab) { grab = null; S.lastCalLine = ""; resetRun(); return; }')
rep('let drag = null;', '''let drag = null, grab = null;
function robotGrab(e) {                               // drag the robot to move it, drag the yellow dot to turn it
  const [x, y] = toMM(e), p = S.start, c = cfg(), dx = x - p.x, dy = y - p.y, u = dx * Math.cos(p.th) + dy * Math.sin(p.th), v = -dx * Math.sin(p.th) + dy * Math.cos(p.th);
  const tol = 14 * MW / cv.getBoundingClientRect().width;
  if (Math.hypot(u - c.ahead - 34, v) < tol + 6) grab = { rot: true };
  else if (u > -60 - tol && u < c.ahead + tol && Math.abs(v) < c.base / 2 + 12 + tol) grab = { ox: dx, oy: dy };
  else return;
  stopPlay(); S.frames = []; S.idx = 0; cv.setPointerCapture(e.pointerId);
}
function robotMove(e) {
  const [x, y] = toMM(e), p = S.start;
  if (grab.rot) p.th = Math.atan2(y - p.y, x - p.x); else { p.x = Math.max(0, Math.min(MW, x - grab.ox)); p.y = Math.max(0, Math.min(MH, y - grab.oy)); }
  draw(); setStatus("Start moved: x " + Math.round(p.x) + " mm, y " + Math.round(p.y) + " mm, heading " + Math.round(p.th * 180 / Math.PI) + "°");
}''')
rep('''function processTrack(im) {                         // picture -> clean black/white mat at real size, start on the line, run
''', '''function processTrack(im) {                         // picture -> clean black/white mat at real size, start on the line, run
  S.adj = ""; if ($("autoAdj").checked) im = cropMat(im);
''')
rep('S.finish = null; refreshGray(); const st = autoStart(lineDark); if (st) S.start = st; resetRun();', 'S.finish = null; refreshGray(); const st = autoStart(lineDark); if (st) S.start = st; fitRobot(); resetRun();')
rep('let mmpx = lineMM / lw;', 'let mmpx = +$("matW").value > 0 ? +$("matW").value / W : lineMM / lw;')
rep('''  setStatus("Track loaded (" + (MW / 1000).toFixed(2)''', '''  setStatus("Track loaded" + S.adj + " (" + (MW / 1000).toFixed(2)''')
rep('''  S.cal = { mn, mx };
  const line = "setCalibrationValues(\\n    " + mn.join(", ") + ",  // Min\\n    " + mx.join(", ") + " // Max\\n);";''',
'''  S.cal = { mn, mx };
  let line = "setCalibrationValues(\\n    " + mn.join(", ") + ",  // Min\\n    " + mx.join(", ") + " // Max\\n);";
  if (c.bot === "spike") { const sw = sim.extra.refl, lo = [], hi = []; for (let t = 0; t < 3000; t++) { R.th = S.start.th + Math.sin(t / 3000 * Math.PI * 4) * 0.7; for (let i = 0; i < c.n; i++) { const v = sw(i); lo[i] = Math.min(lo[i] ?? 100, v); hi[i] = Math.max(hi[i] ?? 0, v); } }
    R.th = S.start.th; const avg = (a) => Math.round(a.reduce((p, q) => p + q, 0) / a.length); line = "BLACK, WHITE = " + avg(lo) + ", " + avg(hi); }
  if (c.bot === "pro") line = "// analogRead: white about " + Math.round(Math.max(...mn)) + ", black about " + Math.round(Math.min(...mx)) + ". digitalRead is HIGH on black.";''')
rep('''  const ta = $("code"), re = /setCalibrationValues\\s*\\([\\s\\S]*?\\);/;''', '''  const ta = $("code"), re = cfg().bot === "spike" ? /^BLACK, WHITE = .*$/m : /setCalibrationValues\\s*\\([\\s\\S]*?\\);/;
  if (cfg().bot === "spike") { ta.value = re.test(ta.value) ? ta.value.replace(re, S.lastCalLine) : S.lastCalLine + "\\n" + ta.value; save(); showTab("code"); return; }''')
rep('''$("nS").addEventListener("change", () => { $("pitch").value = { 4: 16, 8: 12, 16: 8 }[$("nS").value]; S.lastCalLine = ""; save(); resetRun(); });''',
'''$("nS").addEventListener("change", () => { const b = $("bot").value;
  if (b === "viper") $("pitch").value = { 4: 16, 8: 12, 16: 8 }[$("nS").value];
  else { const want = +$("nS").value, have = $("pins").value.split(/[\\s,;]+/).filter(Boolean), pool = BOTS[b].pins.split(",");
    for (const p of pool) if (have.length < want && !have.includes(p)) have.push(p); $("pins").value = have.slice(0, want).join(","); }
  S.lastCalLine = ""; save(); resetRun(); });
$("bot").addEventListener("change", () => { S.codes[S.bot] = $("code").value; S.bot = $("bot").value; botUI(true); $("code").value = S.codes[S.bot] || exampleFor(); S.lastCalLine = ""; save(); resetRun(); });
["pins", "mpins", "cam", "camPort"].forEach((id) => $(id).addEventListener("change", () => { S.lastCalLine = ""; save(); resetRun(); }));''')
rep('$("resetCode").addEventListener("click", () => { $("code").value = EXAMPLE; save(); });', '$("resetCode").addEventListener("click", () => { $("code").value = exampleFor(); save(); });')
rep('''const KEY = "linea-viper-sim:v2", OLD_KEY = "linea-viper-sim:v1";
function save() { try { localStorage.setItem(KEY, JSON.stringify({ code: $("code").value, nS: $("nS").value, pitch: $("pitch").value, ahead: $("ahead").value,
  base: $("base").value, vmax: $("vmax").value, tlim: $("tlim").value, look: $("look").value })); } catch (e) { /* not saved */ } }
function restore() { let o = null, old = null; try { o = JSON.parse(localStorage.getItem(KEY) || "null"); old = JSON.parse(localStorage.getItem(OLD_KEY) || "null"); } catch (e) { o = null; }
  $("code").value = o && typeof o.code === "string" ? o.code : (old && typeof old.code === "string" ? old.code : EXAMPLE);
  if (o) ["look", "nS", "pitch", "ahead", "base", "vmax", "tlim"].forEach((k) => { if (o[k] !== undefined && $(k)) $(k).value = String(o[k]); }); }''',
'''const HUSKY = !!window.__HUSKY_LINE, KEY = HUSKY ? "robot-line-husky:v1" : "robot-line-sim:v1", OLD_KEY = "linea-viper-sim:v2", FIELDS = ["bot", "look", "nS", "pitch", "ahead", "base", "vmax", "tlim", "pins", "mpins", "camPort", "matW"];
function save() { try { const o = { codes: Object.assign({}, S.codes, { [S.bot]: $("code").value }), cam: $("cam").checked, autoAdj: $("autoAdj").checked };
  FIELDS.forEach((k) => { o[k] = $(k).value; }); localStorage.setItem(KEY, JSON.stringify(o)); } catch (e) { /* not saved */ } }
function restore() { let o = null, old = null; try { o = JSON.parse(localStorage.getItem(KEY) || "null"); old = JSON.parse(localStorage.getItem(OLD_KEY) || "null"); } catch (e) { o = null; }
  S.codes = (o && o.codes) || {}; if (!S.codes.viper && old && typeof old.code === "string") S.codes.viper = old.code;
  if (o) { $("bot").value = BOTS[o.bot] ? o.bot : "viper"; botUI(false); FIELDS.forEach((k) => { if (o[k] !== undefined && $(k)) $(k).value = String(o[k]); }); $("cam").checked = !!o.cam; if (o.autoAdj === false) $("autoAdj").checked = false; }
  else if (old) ["look", "nS", "pitch", "ahead", "base", "vmax", "tlim"].forEach((k) => { if (old[k] !== undefined && $(k)) $(k).value = String(old[k]); });
  if (o && o.bot === "spike" && o.mpins === "A,B") { $("mpins").value = "E,B"; $("pins").value = String(o.pins || "").replace(/E/g, "A"); if (/left = Motor\\(Port\\.A, Direction/.test(S.codes.spike || "")) delete S.codes.spike; }   // old default ports
  if (/^SPEED = 1[24]0 {20,}# mm\\/s$/m.test(S.codes.spike || "")) delete S.codes.spike;   // old slow example -> new fast one
  S.bot = $("bot").value; botUI(false); if (o && o.nS) $("nS").value = String(o.nS);
  if (HUSKY) { const fresh = !o || o.bot !== "spike"; $("bot").value = "spike"; S.bot = "spike"; botUI(fresh); $("cam").checked = true; $("bot").disabled = true; $("cam").disabled = true; }   // HuskyLens line tracer
  $("code").value = S.codes[S.bot] || exampleFor(); }''')
rep('window.__viper = { S, runSketch, calibrate, transpile, loadTrack };', 'window.__viper = { S, runSketch, calibrate, transpile, loadTrack, pyToJs, cropMat, processTrack, exampleFor, cfg, draw, track: () => ({ MW, MH, gray, w: mat.width }) };')
VV = open(os.path.join(ROOT, 'robot-lab/assets/viper_versions.json'), encoding='utf-8').read()
rep('const MM_PX = 2;', 'const CHASSIS_V = ' + VV + ';   // arms + sensor holder of the latest LineaViper X chassis for the X4 / X8 / X16 board\nconst MM_PX = 2;')
rep('cx.fillStyle = "rgba(36,42,50,.93)"; polyPath(CHASSIS.plate); cx.fill("evenodd");', 'const CV = CHASSIS_V[c.n] || CHASSIS;\n    cx.fillStyle = "rgba(36,42,50,.93)"; polyPath(CV.plate); cx.fill("evenodd");')
rep('cx.fillStyle = "#4a5562"; polyPath(CHASSIS.crossbar, dx); cx.fill("evenodd");', 'cx.fillStyle = "#4a5562"; polyPath(CV.crossbar, dx); cx.fill("evenodd");')
rep('<option value="chassis" selected>MR.D LineaViper X16 chassis</option>', '<option value="chassis" selected>MR.D LineaViper X chassis (follows the board)</option>')
JS = open(os.path.join(ROOT, 'robot-lab/src/line_sim_extra.js'), encoding='utf-8').read()
rep('/* ---------------- run, record, play back ---------------- */', JS + '\n/* ---------------- run, record, play back ---------------- */')
open(os.path.join(ROOT, 'robot-lab/src/line_sim.src.html'), 'w', encoding='utf-8').write(s)
print('line_sim.src.html', len(s))

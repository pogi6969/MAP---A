/* ---------------- robots: LineaViper, MOTION 2350 Pro (Arduino), SPIKE Prime (Pybricks) ---------------- */
const BOTS = {
  viper: { n: [4, 8, 16], def: 16, ahead: 124, base: 101, vmax: 1200 },
  pro: { n: [1, 2, 3, 4, 5, 6, 7, 8], def: 5, pitch: 15, ahead: 80, base: 120, vmax: 600, pins: "26,27,28,0,1,2,3,4", mpins: "8,9,10,11" },
  spike: { n: [1, 2, 3, 4], def: 2, pitch: 26, ahead: 60, base: 112, vmax: 480, pins: "C,D,A,F", mpins: "E,B" },
};
S.codes = {}; S.bot = "viper";
function botUI(changed) {
  const b = $("bot").value, B = BOTS[b], sel = $("nS"), cur = +sel.value;
  sel.innerHTML = B.n.map((n) => '<option value="' + n + '">' + (b === "viper" ? "Linea Viper X" + n : n + " sensor" + (n > 1 ? "s" : "")) + "</option>").join("");
  sel.value = String(!changed && B.n.includes(cur) ? cur : B.def);
  if (changed) {
    $("pitch").value = b === "viper" ? { 4: 16, 8: 12, 16: 8 }[sel.value] : B.pitch; $("ahead").value = B.ahead; $("base").value = B.base; $("vmax").value = B.vmax;
    if (B.pins) { $("pins").value = B.pins.split(",").slice(0, +sel.value).join(","); $("mpins").value = B.mpins; }
    if (b !== "viper") $("look").value = "simple";
    else { $("look").value = "chassis"; $("base").value = Math.round(CHASSIS.base); $("ahead").value = Math.round(CHASSIS.ahead); }   // the Viper always looks and drives like your X16 chassis
  }
  document.querySelectorAll("[data-bots]").forEach((el) => { el.hidden = !el.dataset.bots.split(" ").includes(b); });
  $("codeHint").innerHTML = { viper: "Same code as the real robot. <code>#include &lt;LINEAVIPER_X16.h&gt;</code> is fine here.",
    pro: "Arduino sketch for the MOTION 2350 Pro: <code>setup()</code> and <code>loop()</code>, sensor and motor pins from the Robot tab.",
    spike: "Pybricks program for SPIKE Prime, same as on code.pybricks.com. Load example makes one for your sensors." }[b];
  $("robotHint").textContent = { viper: "MR.D LineaViper X chassis (PULSE 850 motors, F1 wing): the arms and sensor holder follow the board (X4, X8 with its sensor window, X16). Wheels 101 mm apart, sensors 124 mm ahead. Sensor 0 is the left end.",
    pro: "Sensor pins are listed left to right (digital IR modules: HIGH on black). Motors: M1 = left, M2 = right.",
    spike: "Colour sensor ports left to right, motor ports left,right. Tick HuskyLens for camera line tracking." }[b];
  $("calIns").hidden = b === "pro";
}
function liveVals(c) { try { const sim = makeSim(c, false); return sim.calib(sim.raw()); } catch (e) { return new Array(c.n).fill(0); } }
const BOT_API = {
  pro({ R, c, api, raw, motor, sensorPos, guard }) {
    const pw = {}, mp = c.mpins.map(Number), idx = (p) => c.pins.findIndex((q) => +q === +p);
    const setM = () => { const g = (p) => pw[p] || 0; motor(g(mp[0]) - g(mp[1]), g(mp[2]) - g(mp[3])); };
    Object.assign(api, {
      digitalRead(p) { guard(); if (+p === 20 || +p === 21) return R.t < 300 ? 0 : 1; const i = idx(p); if (i < 0) return 0; const [x, y] = sensorPos(i); return darkAt(x, y) > 0.5 ? 1 : 0; },
      analogRead(p) { guard(); const i = idx(p); return i < 0 ? 0 : Math.max(0, Math.min(1023, raw()[i])); },
      analogWrite(p, v) { if (mp.includes(+p)) { pw[+p] = Math.max(0, Math.min(255, +v || 0)); setM(); } },
      digitalWrite(p, v) { if (mp.includes(+p)) { pw[+p] = v ? 255 : 0; setM(); } },
      analogWriteFreq() {}, analogWriteRange() {}, analogReadResolution() {}, tone() {}, noTone() {}, A0: 26, A1: 27, A2: 28, A3: 29,
    });
    return {};
  },
  spike({ R, c, api, step, motor, sensorPos, log, guard }) {
    const dirs = {}, sp = { l: 0, r: 0 }, KW = {}, clearK = () => { for (const k in KW) delete KW[k]; };
    let drv = { D: 56, A: c.base, ss: 250, tr: 150 }, d0 = 0, a0 = R.th;
    const apply = () => motor(sp.l / c.vmax * 255, sp.r / c.vmax * 255);
    const phys = (port, v) => { const side = port === c.mpins[0] ? "l" : port === c.mpins[1] ? "r" : null; if (!side) return;
      sp[side] = v * (dirs[port] || 1) * (side === "l" ? -1 : 1); apply(); };
    const refl = (i) => { const [x, y] = sensorPos(i); return Math.round(Math.max(0, Math.min(100, 96 - darkAt(x, y) * 86 - (i % 3) + (Math.random() - 0.5) * 3))); };
    const pidx = (p) => c.pins.indexOf(String(p).toUpperCase());
    function Motor(port, dir) { port = String(port).toUpperCase(); dirs[port] = dir === -1 ? -1 : 1;
      const wheel = () => (port === c.mpins[0] ? -(R.dl || 0) : (R.dr || 0)) * dirs[port];
      return { _p: port, run(s) { phys(port, (+s || 0) * Math.PI * drv.D / 360); }, dc(d) { phys(port, (+d || 0) / 100 * c.vmax); },
        stop() { phys(port, 0); }, brake() { phys(port, 0); }, hold() { phys(port, 0); }, angle: () => Math.round(wheel() * 360 / (Math.PI * drv.D)),
        reset_angle() {}, speed: () => 0, run_time(s, t) { this.run(s); step(+t || 0); this.stop(); }, run_angle(s, a) { this.run(Math.sign(a || 1) * Math.abs(s)); step(Math.abs((+a || 0) / (+s || 1)) * 1000); this.stop(); } };
    }
    function DriveBase(l, r, D, A) {
      drv = { D: +D || 56, A: +A || c.base, ss: 250, tr: 150 };
      const self = {
        drive(v, w) { const k = (+w || 0) * Math.PI / 180 * drv.A / 2; phys(l._p, (+v || 0) + k); phys(r._p, (+v || 0) - k); },
        stop() { phys(l._p, 0); phys(r._p, 0); }, brake() { self.stop(); },
        straight(mm) { const x0 = R.x, y0 = R.y, t0 = R.th, n = Math.abs(+mm || 0); self.drive(Math.sign(+mm || 0) * drv.ss, 0); let k = 0;
          while (Math.abs((R.x - x0) * Math.cos(t0) + (R.y - y0) * Math.sin(t0)) < n - drv.ss * 0.03 && k++ < 120000) step(1); self.stop(); step(60); },
        turn(deg) { const s0 = R.th, tg = Math.abs(+deg || 0) * Math.PI / 180; self.drive(0, Math.sign(+deg || 0) * drv.tr); let k = 0;
          while (Math.abs(R.th - s0) < tg - drv.tr * Math.PI / 180 * 0.03 && k++ < 120000) step(1); self.stop(); step(60); },
        settings(ss, sa, tr) { if (KW.straight_speed != null) drv.ss = +KW.straight_speed; else if (ss != null && !("turn_rate" in KW)) drv.ss = +ss;
          if (KW.turn_rate != null) drv.tr = +KW.turn_rate; clearK(); },
        distance: () => Math.round((R.sd || 0) - d0), angle: () => Math.round((R.th - a0) * 180 / Math.PI), reset() { d0 = R.sd || 0; a0 = R.th; },
        use_gyro() {}, done: () => true, state: () => [self.distance(), (R.vl + R.vr) / 2, self.angle(), 0], curve(rad, deg) { self.turn(deg); },
      };
      return self;
    }
    function ColorSensor(port) { const i = pidx(port); if (i < 0) log("[sim] no colour sensor on port " + port + " in the Robot tab: it reads white");
      const v = () => { guard(); return i < 0 ? 96 : refl(i); };
      return { reflection: v, color() { const q = v(); return q < 30 ? "BLACK" : q > 65 ? "WHITE" : "NONE"; }, ambient: () => 40, hsv() { return { h: 0, s: 0, v: v() }; }, lights: { on() {}, off() {} }, detectable_colors() {} };
    }
    function camArrow() {                        // HuskyLens line tracking: the line seen in a 320 x 240 picture ahead of the robot
      const f = [Math.cos(R.th), Math.sin(R.th)], rt = [-Math.sin(R.th), Math.cos(R.th)], cxm = R.x + f[0] * c.ahead, cym = R.y + f[1] * c.ahead, pts = [];
      const lineDark = !(S.bgDark > 0.5), G = new Uint8Array(32 * 24);
      for (let j = 0; j < 24; j++) for (let i = 0; i < 32; i++) {
        const v = j * 10 + 5, u = i * 10 + 5, k = 1 - v / 240, d = 25 + k * 110, hw = 45 + k * 55, lat = (u / 320 - 0.5) * 2 * hw;
        const dk = darkAt(cxm + f[0] * d + rt[0] * lat, cym + f[1] * d + rt[1] * lat);
        if ((dk > 0.5) === lineDark) G[j * 32 + i] = 1;
      }
      let seed = -1, bd = 1e9;                      // like the real camera: follow the line nearest the robot (bottom middle)
      for (let j = 23; j >= 0 && seed < 0; j--) for (let i = 0; i < 32; i++) if (G[j * 32 + i] && Math.abs(i - 15.5) < bd) { bd = Math.abs(i - 15.5); seed = j * 32 + i; }
      if (seed >= 0) { const q = [seed]; G[seed] = 2;
        while (q.length) { const k = q.pop(), i = k % 32, j = (k - i) / 32; pts.push([i * 10 + 5, j * 10 + 5]);
          for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) { const ii = i + di, jj = j + dj; if (ii >= 0 && jj >= 0 && ii < 32 && jj < 24 && G[jj * 32 + ii] === 1) { G[jj * 32 + ii] = 2; q.push(jj * 32 + ii); } } } }
      if (pts.length < 5) return null;
      let mx = 0, my = 0; for (const p of pts) { mx += p[0]; my += p[1]; } mx /= pts.length; my /= pts.length;
      let sxx = 0, syy = 0, sxy = 0; for (const [u, v] of pts) { sxx += (u - mx) ** 2; syy += (v - my) ** 2; sxy += (u - mx) * (v - my); }
      const a = 0.5 * Math.atan2(2 * sxy, sxx - syy), du = Math.cos(a), dv = Math.sin(a);
      let lo = Infinity, hi = -Infinity; for (const [u, v] of pts) { const t = (u - mx) * du + (v - my) * dv; lo = Math.min(lo, t); hi = Math.max(hi, t); }
      let A = [mx + du * lo, my + dv * lo], B = [mx + du * hi, my + dv * hi]; if (A[1] < B[1]) { const q = A; A = B; B = q; }
      return [A[0], A[1], B[0], B[1]].map(Math.round);
    }
    function HuskyLens(port) { if (!c.cam) log("[sim] tick HuskyLens in the Robot tab to put a camera on the robot");
      return { ok: !!c.cam, baud: 9600, knock: () => true, line_mode: () => true, color_mode: () => true, cmd: () => 0x2E,
        arrows() { guard(); step(12); const a = c.cam ? camArrow() : null; return a ? [[1, ...a]] : []; }, blocks() { step(12); return []; } };
    }
    const hub = () => ({ display: { text() {}, number() {}, icon() {}, char() {}, off() {}, pixel() {}, orientation() {} }, light: { on() {}, off() {}, blink() {}, animate() {} },
      speaker: { beep() {}, play_notes() {}, volume() {} }, buttons: { pressed: () => new Set() }, system: { set_stop_button() {}, storage: () => new Uint8Array(0) },
      imu: { heading: () => (R.th - S.start.th) * 180 / Math.PI, reset_heading() {}, ready: () => true, tilt: () => [0, 0], angular_velocity: () => [0, 0, 0], acceleration: () => [0, 0, 0] },
      battery: { voltage: () => 8000, current: () => 100 } });
    const pyStr = (v) => v === true ? "True" : v === false ? "False" : v == null ? "None" : Array.isArray(v) ? "[" + v.map(pyStr).join(", ") + "]" : typeof v === "number" && !Number.isInteger(v) ? String(Math.round(v * 1e6) / 1e6) : String(v);
    const names = (keys) => Object.fromEntries(keys.split(" ").map((k) => [k, k]));
    const um = Object.assign({}, Math, { pi: Math.PI, e: Math.E, fabs: Math.abs, copysign: (a, b) => Math.abs(a) * Math.sign(b || 1), radians: (d) => d * Math.PI / 180, degrees: (r) => r * 180 / Math.PI });
    Object.assign(api, {
      Port: names("A B C D E F"), Direction: { CLOCKWISE: 1, COUNTERCLOCKWISE: -1 }, Color: names("BLACK WHITE RED GREEN BLUE YELLOW CYAN MAGENTA ORANGE VIOLET GRAY NONE"),
      Button: names("LEFT RIGHT CENTER BLUETOOTH"), Stop: names("COAST BRAKE HOLD"), Icon: new Proxy({}, { get: (o, k) => k }), Side: names("TOP BOTTOM LEFT RIGHT FRONT BACK"), Axis: names("X Y Z"),
      PrimeHub: hub, InventorHub: hub, EssentialHub: hub, Motor, DriveBase, GyroDriveBase: DriveBase, ColorSensor, HuskyLens, UARTDevice() { return {}; },
      UltrasonicSensor() { return { distance: () => 2000, lights: { on() {}, off() {} } }; }, ForceSensor() { return { pressed: () => false, force: () => 0, touched: () => false }; },
      wait(ms) { step(Math.max(0, Math.round(+ms || 0))); }, StopWatch() { let t0 = R.t, ps = null; return { time: () => (ps ?? R.t) - t0, reset() { t0 = R.t; }, pause() { ps = R.t; }, resume() { if (ps != null) { t0 += R.t - ps; ps = null; } } }; },
      print(...a) { log(a.map(pyStr).join(" ")); clearK(); }, len: (x) => (x && x.length != null ? x.length : x instanceof Set ? x.size : Object.keys(x || {}).length),
      range(a, b, st) { if (b === undefined) { b = a; a = 0; } st = st || 1; const o = []; for (let i = a; st > 0 ? i < b : i > b; i += st) { o.push(i); if (o.length > 1e6) break; } return o; },
      enumerate: (x) => [...x].map((v, i) => [i, v]), abs: Math.abs, sum: (x) => [...x].reduce((p, q) => p + q, 0),
      min: (...a) => (a.length === 1 ? Math.min(...a[0]) : Math.min(...a)), max: (...a) => (a.length === 1 ? Math.max(...a[0]) : Math.max(...a)),
      round: (x, n) => (n ? Math.round(x * 10 ** n) / 10 ** n : Math.round(x)), int: (x) => Math.trunc(+x), float: (x) => +x, str: pyStr, bool: (x) => __t(x), list: (x) => (x ? [...x] : []),
      umath: um, math: um, __k: KW, __t, __in: (a, b) => (Array.isArray(b) || typeof b === "string" ? b.includes(a) : b instanceof Set ? b.has(a) : a in Object(b)), __it: (x) => (x instanceof Set || Array.isArray(x) || typeof x === "string" ? x : Object.keys(x)),
    });
    return { refl };
  },
};
function __t(v) { return Array.isArray(v) || typeof v === "string" ? v.length > 0 : v instanceof Set ? v.size > 0 : !!v; }
for (const [k, f] of Object.entries({ append(v) { this.push(v); }, insert(i, v) { this.splice(i, 0, v); }, remove(v) { const i = this.indexOf(v); if (i >= 0) this.splice(i, 1); },
  index(v) { return this.indexOf(v); }, clear() { this.length = 0; }, copy() { return this.slice(); }, count(v) { return this.filter((q) => q === v).length; }, extend(a) { this.push(...a); } }))
  if (!Array.prototype[k]) Object.defineProperty(Array.prototype, k, { value: f, configurable: true, writable: true });
for (const [k, f] of Object.entries({ upper() { return this.toUpperCase(); }, lower() { return this.toLowerCase(); }, strip() { return this.trim(); }, join(a) { return [...a].join(this); },
  startswith(p) { return this.startsWith(p); }, endswith(p) { return this.endsWith(p); } }))
  if (!String.prototype[k]) Object.defineProperty(String.prototype, k, { value: f, configurable: true, writable: true });

/* ---------------- Pybricks Python -> JavaScript (the parts a robot program uses) ---------------- */
function pyToJs(src) {
  const STR = [], mask = (line) => line.replace(/([fFrRbB]?)("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')/g, (m, p, q) => { STR.push([p.toLowerCase(), q]); return "\u0001" + (STR.length - 1) + "\u0002"; });
  const depthOf = (t) => { let d = 0; for (const ch of t) { if ("([{".includes(ch)) d++; else if (")]}".includes(ch)) d--; } return d; };
  const L = []; let skip = -1, buf = null, bufInd = 0, depth = 0;
  for (const rawLine of src.replace(/\r/g, "").replace(/\t/g, "    ").split("\n")) {
    const line = mask(rawLine).replace(/#.*$/, ""), t = line.trim(), ind = line.match(/^ */)[0].length;
    if (buf === null) {
      if (!t) continue;
      if (skip >= 0) { if (ind <= skip) skip = -1; else continue; }
      if (/^class\s+HuskyLens\b/.test(t)) { skip = ind; continue; }
      buf = t; bufInd = ind; depth = depthOf(t);
    } else { buf += " " + t; depth += depthOf(t); }
    if (depth > 0 || /\\$/.test(buf)) { buf = buf.replace(/\\$/, ""); continue; }
    const hm = buf.match(/^(if|elif|else|while|for|def|try|except|finally|with)\b/);
    if (hm) {                                     // header with the body on the same line
      let d = 0, at = -1;
      for (let i = 0; i < buf.length; i++) { const ch = buf[i]; if ("([{".includes(ch)) d++; else if (")]}".includes(ch)) d--; else if (ch === ":" && d === 0) { at = i; break; } }
      if (at >= 0 && buf.slice(at + 1).trim()) { L.push([bufInd, buf.slice(0, at + 1)]); L.push([bufInd + 4, buf.slice(at + 1).trim()]); buf = null; continue; }
    }
    L.push([bufInd, buf]); buf = null;
  }
  const RESERVED = /\b(new|function|var|this|default|case|switch|typeof|void|let|const|enum|instanceof|do|static|super|extends|export|delete|arguments|eval|catch|throw|debugger|interface|package|private|protected|public|implements|yield|await)\b/g;
  const expr = (e) => {
    e = e.replace(RESERVED, "$1_").replace(/\bTrue\b/g, "true").replace(/\bFalse\b/g, "false");
    e = e.replace(/\bis\s+not\s+None\b/g, "!= null").replace(/\bis\s+None\b/g, "== null").replace(/\bNone\b/g, "null").replace(/\bis\s+not\b/g, "!==").replace(/\bis\b/g, "===");
    e = e.replace(/([\w.\]\)\u0002]+)\s+not\s+in\s+([\w.]+(?:\([^()]*\))?)/g, "!__in($1, $2)").replace(/([\w.\]\)\u0002]+)\s+in\s+([\w.]+(?:\([^()]*\))?)/g, "__in($1, $2)");
    e = e.replace(/\band\b/g, "&&").replace(/\bor\b/g, "||").replace(/\bnot\b/g, "!");
    e = e.replace(/(^|[(,=:]\s*)([^(),=]+?)\s+if\s+([^(),]+?)\s+else\s+([^(),]+?)(?=\s*[),]|$)/g, "$1(($3) ? ($2) : ($4))");
    e = e.replace(/([\w.\]\)]+)\s*\/\/\s*([\w.]+(?:\([^()]*\))?)/g, "Math.floor($1 / $2)");
    e = e.replace(/([(,]\s*)([A-Za-z_]\w*)\s*=(?!=)/g, "$1__k.$2=");
    return e;
  };
  const tuple = (e) => { let d = 0; for (const ch of e) { if ("([{".includes(ch)) d++; else if (")]}".includes(ch)) d--; else if (ch === "," && d === 0) return "[" + expr(e) + "]"; } return expr(e); };
  const ASSIGN = /^([A-Za-z_][\w.]*(?:\[[^\]]*\])*(?:\s*,\s*[A-Za-z_][\w.]*(?:\[[^\]]*\])*)*)\s*(=|\+=|-=|\*=|\/=|\/\/=|%=|\*\*=|&=|\|=|\^=|<<=|>>=)(?!=)\s*(.*)$/;
  const assigned = (from, to) => {               // names a block assigns (Python makes them local)
    const set = new Set(), glob = new Set();
    for (let i = from; i < to; i++) {
      const t = L[i][1]; let m;
      if ((m = t.match(/^(?:global|nonlocal)\s+(.*)$/))) m[1].split(",").forEach((n) => glob.add(n.trim()));
      else if ((m = t.match(/^for\s+(.+?)\s+in\s/))) m[1].split(",").forEach((n) => set.add(n.trim()));
      else if ((m = t.match(ASSIGN))) m[1].split(",").forEach((n) => { n = n.trim(); if (/^[A-Za-z_]\w*$/.test(n)) set.add(n); });
    }
    glob.forEach((n) => set.delete(n));
    return set;
  };
  const out = [], stack = [], blockEnd = (i) => { let j = i + 1; while (j < L.length && L[j][0] > L[i][0]) j++; return j; };
  const inDef = new Array(L.length).fill(false);
  for (let i = 0; i < L.length; i++) if (/^def\s/.test(L[i][1])) for (let j = i; j < blockEnd(i); j++) inDef[j] = true;
  const top = new Set(); { const all = L.map((x, i) => i).filter((i) => !inDef[i]); for (const i of all) assigned(i, i + 1).forEach((n) => top.add(n)); }
  if (top.size) out.push("let " + [...top].map((n) => n.replace(RESERVED, "$1_")).join(", ") + ";");
  for (let i = 0; i < L.length; i++) {
    const [ind, t] = L[i], pad = " ".repeat(ind), clause = /^(elif|else|except|finally)\b/.test(t);
    while (stack.length && ind <= stack[stack.length - 1]) { if (clause && ind === stack[stack.length - 1]) break; out.push(" ".repeat(stack.pop()) + "}"); }
    if (clause && stack.length && stack[stack.length - 1] === ind) stack.pop(); else if (clause) throw new Error("'" + t.split(/\W/)[0] + "' without an if/try before it: " + t);
    let m; const open = (h) => { out.push(pad + h); stack.push(ind); };
    if ((m = t.match(/^(if|elif|while)\s+(.*):$/))) open((m[1] === "elif" ? "} else if" : m[1]) + " (__t(" + expr(m[2]) + ")) {" + (m[1] === "while" ? " __tick();" : ""));
    else if (t === "else:") open("} else {");
    else if ((m = t.match(/^for\s+(.+?)\s+in\s+(.*):$/))) { const v = m[1].includes(",") ? "[" + m[1] + "]" : m[1]; open("for (" + v.replace(RESERVED, "$1_") + " of __it(" + expr(m[2]) + ")) { __tick();"); }
    else if ((m = t.match(/^def\s+(\w+)\s*\((.*)\)\s*:$/))) {
      const params = m[2].split(",").map((p) => p.trim()).filter(Boolean).map((p) => p.replace(/^\*(\w+)$/, "...$1").replace(/=/, " = ")), pn = params.map((p) => p.replace(/^\.\.\./, "").split(" ")[0]);
      const loc = [...assigned(i + 1, blockEnd(i))].filter((n) => !pn.includes(n));
      open("function " + m[1] + "(" + params.map(expr).join(", ") + ") {" + (loc.length ? " let " + loc.map((n) => n.replace(RESERVED, "$1_")).join(", ") + ";" : ""));
    }
    else if (t === "try:") open("try {");
    else if (/^except\b.*:$/.test(t)) open("} catch (__e) { if (__e && (__e.__sim || __e instanceof RangeError)) throw __e;");
    else if (t === "finally:") open("} finally {");
    else if (/^(class|with|lambda|async)\b/.test(t)) throw new Error("The sim does not run '" + t.split(/\W/)[0] + "' (only class HuskyLens is allowed): " + t);
    else if (/^(import|from)\s/.test(t) || /^(global|nonlocal|del|assert)\b/.test(t)) continue;
    else if (t === "pass") out.push(pad + ";");
    else if (/^(break|continue)$/.test(t)) out.push(pad + t + ";");
    else if ((m = t.match(/^return\b\s*(.*)$/))) out.push(pad + "return" + (m[1] ? " " + tuple(m[1]) : "") + ";");
    else if (/^raise\b/.test(t)) out.push(pad + "throw new Error(" + JSON.stringify(t) + ");");
    else if ((m = t.match(ASSIGN))) {
      const tg = m[1].replace(RESERVED, "$1_"), op = m[2], rhs = m[3];
      if (tg.includes(",")) out.push(pad + "[" + tg + "] = " + tuple(rhs) + ";");
      else if (op === "//=") out.push(pad + tg + " = Math.floor(" + tg + " / (" + expr(rhs) + "));");
      else out.push(pad + tg + " " + op + " " + tuple(rhs) + ";");
    } else out.push(pad + expr(t) + ";");
  }
  while (stack.length) out.push(" ".repeat(stack.pop()) + "}");
  return out.join("\n").replace(/\u0001(\d+)\u0002/g, (x, i) => {
    const [p, q] = STR[+i], tri = q.startsWith('"""') || q.startsWith("'''"), body = tri ? q.slice(3, -3) : q.slice(1, -1);
    if (p.includes("f")) return "`" + body.replace(/`/g, "\\`").replace(/\{([^{}]+)\}/g, (y, e) => { const [ex, fmt] = e.split(":"); const j = expr(ex);
      return "${" + (fmt && /\.(\d+)f/.test(fmt) ? "(+(" + j + ")).toFixed(" + fmt.match(/\.(\d+)f/)[1] + ")" : j) + "}"; }) + "`";
    return tri ? JSON.stringify(body) : q;
  });
}

/* ---------------- example programs for the robot and sensors in the Robot tab ---------------- */
function exampleFor() {
  const c = cfg();
  if (c.bot === "viper") return EXAMPLE;
  if (c.bot === "pro") {
    const p = c.pins.slice(0, c.n), m = c.mpins;
    return `// Line follower - Cytron MOTION 2350 Pro (Arduino, Earle Philhower RP2040/RP2350 core)
const int M1A = ${m[0] || 8}, M1B = ${m[1] || 9}, M2A = ${m[2] || 10}, M2B = ${m[3] || 11};   // left motor M1, right motor M2
const int N = ${c.n};
const int IR[N] = {${p.join(", ")}};      // IR sensors from left to right (HIGH = black line)
const int SPEED = 110;
const float KP = ${c.n > 1 ? 45 : 60}, KD = 160;
float lastErr = 0;

void motor(int a, int b, int v) {
  v = constrain(v, -255, 255);
  if (v >= 0) { analogWrite(a, v); analogWrite(b, 0); } else { analogWrite(a, 0); analogWrite(b, -v); }
}

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < N; i++) pinMode(IR[i], INPUT);
  pinMode(20, INPUT_PULLUP);
  while (digitalRead(20) == HIGH) delay(5);   // press button GP20 to start
  delay(300);
}

void loop() {
  int sum = 0, count = 0;
  for (int i = 0; i < N; i++) {
    if (digitalRead(IR[i]) == HIGH) { sum += 2 * i - (N - 1); count++; }
  }
  float err;
  if (count == 0) err = lastErr > 0 ? N : -N;     // line lost: turn back the way it went
  else err = (float)sum / count;${c.n === 1 ? "\n  if (count == 0) err = 1; else err = -1;         // one sensor: follow the left edge of the line" : ""}
  float corr = KP * err + KD * (err - lastErr);
  lastErr = err;
  motor(M1A, M1B, SPEED + corr);
  motor(M2A, M2B, SPEED - corr);
  delay(4);
}
`;
  }
  const ports = c.pins.slice(0, c.n), L = c.mpins[0] || "E", Rp = c.mpins[1] || "B";
  const head = `from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, ColorSensor
from pybricks.parameters import Port, Direction
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
${c.cam ? "from pybricks.iodevices import UARTDevice\n" : ""}
hub = PrimeHub()
left = Motor(Port.${L}, Direction.COUNTERCLOCKWISE)
right = Motor(Port.${Rp})
robot = DriveBase(left, right, wheel_diameter=56, axle_track=${Math.round(c.base)})
`;
  if (c.cam) return head + "\n\n" + $("huskyClass").textContent.trim() + `


cam = HuskyLens(Port.${c.camPort || "F"}, 9600, 2)     # power from hub cable pin 2 (LM2596 board)
print("HuskyLens", "OK" if cam.ok else "not answering")
cam.line_mode()                         # Line Tracking: learn the line on the camera first
FAST, SLOW = 400, 150                  # mm/s on straights / in sharp curves
KP = 1.2                               # deg/s per pixel the line is off the picture centre
KA = 0.6                               # deg/s per pixel the arrow leans (line bending ahead)
KD = 2.0                               # damping
last = 0

while True:
    arrows = cam.arrows()
    if arrows:
        a = arrows[0]                   # (id, x_tail, y_tail, x_head, y_head)
        error = (a[1] + a[3]) / 2 - 160 # + = line is right of the centre
        lean = a[3] - a[1]              # + = line bends to the right ahead
        steer = KP * error + KA * lean + KD * (error - last)
        robot.drive(max(SLOW, FAST - abs(steer) * 1.5), steer)   # slow down in curves
        last = error
    else:                               # line lost: spin back the way it went
        robot.drive(60, 300 if last > 0 else -300)
`;
  if (c.n === 1) return head + `
sensor = ColorSensor(Port.${ports[0] || "C"})
BLACK, WHITE = 10, 95                   # reflection on the line and on the mat (Calibrate tab)
TARGET = (BLACK + WHITE) / 2            # follow the left edge of the line
FAST, SLOW = 400, 120                     # mm/s on straights / in sharp curves
KP, KD = 6.0, 24.0                       # deg/s per % of reflection
last = 0

while True:
    error = sensor.reflection() - TARGET
    speed = max(SLOW, FAST - abs(error) * 8)   # slow down when far off the edge
    robot.drive(speed, KP * error + KD * (error - last))   # white: turn right onto the line, black: turn left
    last = error
    wait(2)
`;
  return head + `
sensors = [${ports.map((p) => "ColorSensor(Port." + p + ")").join(", ")}]   # left to right
BLACK, WHITE = 10, 95                   # reflection on the line and on the mat (Calibrate tab)
FAST, SLOW = 480, ${c.n === 2 ? 200 : 180}                     # mm/s on straights / in sharp curves
KP, KD = ${c.n === 2 ? "2.0" : "4.0"}, ${c.n === 2 ? "10.0" : "20.0"}                       # steering
n = len(sensors)
last = 0

while True:
    error = 0
    seen = False
    for i in range(n):
        dark = WHITE - sensors[i].reflection()
        if dark > (WHITE - BLACK) / 2:
            seen = True
        error += dark * (2 * i / (n - 1) - 1)    # left sensor -1 ... right sensor +1
    if not seen and abs(last) > 20:             # lost the line: turn back hard the way it went
        error = ${c.n === 2 ? 110 : 100} if last > 0 else -${c.n === 2 ? 110 : 100}
    speed = max(SLOW, FAST - abs(error) * ${c.n === 2 ? 1.5 : 4})   # slow down in curves
    robot.drive(speed, KP * error + KD * (error - last))
    last = error
    wait(2)
`;
}

/* ---------------- uploaded photo: find the mat, straighten it, cut off the table, fit the robot ---------------- */
function hull(P) {
  P = P.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), lo = [], up = [];
  for (const p of P) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], p) <= 0) lo.pop(); lo.push(p); }
  for (let i = P.length - 1; i >= 0; i--) { const p = P[i]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], p) <= 0) up.pop(); up.push(p); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}
function cropMat(im) {
  const k = Math.min(1, 1400 / Math.max(im.width, im.height)), W = Math.max(8, Math.round(im.width * k)), H = Math.max(8, Math.round(im.height * k));
  const c = document.createElement("canvas"); c.width = W; c.height = H;
  const x = c.getContext("2d", { willReadFrequently: true }); x.drawImage(im, 0, 0, W, H);
  const d = x.getImageData(0, 0, W, H).data, g = new Uint8Array(W * H);
  for (let i = 0, j = 0; i < g.length; i++, j += 4) g[i] = (d[j] * 77 + d[j + 1] * 150 + d[j + 2] * 29) >> 8;
  const thr = otsu(g);
  for (const bright of [true, false]) {
    const m = new Uint8Array(W * H); for (let i = 0; i < g.length; i++) m[i] = (g[i] >= thr) === bright ? 1 : 0;
    const seen = new Uint8Array(W * H), st = new Int32Array(W * H); let best = null, bn = 0;
    for (let i = 0; i < m.length; i++) {
      if (!m[i] || seen[i]) continue;
      let sp = 0, n = 0; const rows = new Map(); st[sp++] = i; seen[i] = 1;
      while (sp) { const q = st[--sp], xx = q % W, y = (q - xx) / W; n++;
        const e = rows.get(y); if (!e) rows.set(y, [xx, xx]); else { if (xx < e[0]) e[0] = xx; if (xx > e[1]) e[1] = xx; }
        if (xx > 0 && m[q - 1] && !seen[q - 1]) { seen[q - 1] = 1; st[sp++] = q - 1; } if (xx < W - 1 && m[q + 1] && !seen[q + 1]) { seen[q + 1] = 1; st[sp++] = q + 1; }
        if (y > 0 && m[q - W] && !seen[q - W]) { seen[q - W] = 1; st[sp++] = q - W; } if (y < H - 1 && m[q + W] && !seen[q + W]) { seen[q + W] = 1; st[sp++] = q + W; } }
      if (n > bn) { bn = n; best = rows; }
    }
    if (!best || bn < 0.15 * W * H) continue;
    const pts = []; best.forEach((e, y) => pts.push([e[0], y], [e[1], y]));
    const hl = hull(pts); let A = 0; for (let i = 0; i < hl.length; i++) { const p = hl[i], q = hl[(i + 1) % hl.length]; A += p[0] * q[1] - q[0] * p[1]; } A = Math.abs(A) / 2;
    if (bn < 0.55 * A) continue;                    // not a solid mat (a line, or the table)
    let bestA = Infinity, r = null;
    for (let i = 0; i < hl.length; i++) {
      const a = hl[i], b = hl[(i + 1) % hl.length], t = Math.atan2(b[1] - a[1], b[0] - a[0]), cs = Math.cos(t), sn = Math.sin(t);
      let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
      for (const p of hl) { const u = p[0] * cs + p[1] * sn, v = -p[0] * sn + p[1] * cs; u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v); }
      if ((u1 - u0) * (v1 - v0) < bestA) { bestA = (u1 - u0) * (v1 - v0); r = { t, u0, u1, v0, v1 }; }
    }
    let { t, u0, u1, v0, v1 } = r;
    while (t > Math.PI / 4) { t -= Math.PI / 2; [u0, u1, v0, v1] = [v0, v1, -u1, -u0]; }
    while (t <= -Math.PI / 4) { t += Math.PI / 2; [u0, u1, v0, v1] = [-v1, -v0, u0, u1]; }
    if (bestA > 0.93 * W * H && Math.abs(t) < 0.01) return c;   // the picture is already just the mat
    const inset = 0.012 * Math.max(u1 - u0, v1 - v0), ow = Math.round(u1 - u0 - 2 * inset), oh = Math.round(v1 - v0 - 2 * inset);
    if (ow < 40 || oh < 40) return c;
    const o = document.createElement("canvas"); o.width = ow; o.height = oh;
    const ox = o.getContext("2d", { willReadFrequently: true }), cs = Math.cos(t), sn = Math.sin(t);
    ox.setTransform(cs, -sn, sn, cs, -(u0 + inset), -(v0 + inset)); ox.drawImage(c, 0, 0);
    S.adj = ": mat found" + (Math.abs(t) > 0.01 ? ", straightened " + (t * 180 / Math.PI).toFixed(1) + "°" : "") + ", table cut off";
    return o;
  }
  return c;
}
function fitRobot() {                                 // track too small for the robot: scale it up so the robot fits
  const c = cfg(), need = 6 * (c.ahead + 60);
  if (Math.min(MW, MH) >= need) return;
  const f = need / Math.min(MW, MH), old = mat, nm = document.createElement("canvas"); nm.width = old.width; nm.height = old.height; nm.getContext("2d").drawImage(old, 0, 0);
  newMat(MW * f, MH * f); mctx.imageSmoothingEnabled = true; mctx.drawImage(nm, 0, 0, mat.width, mat.height);
  S.start = { x: S.start.x * f, y: S.start.y * f, th: S.start.th }; if (S.finish) S.finish = { x: S.finish.x * f, y: S.finish.y * f };
  S.adj = (S.adj || "") + ", scaled ×" + f.toFixed(2) + " to fit the robot"; refreshGray();
}

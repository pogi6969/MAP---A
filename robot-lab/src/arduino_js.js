/* Arduino sketch -> JavaScript for the simulators (your own code in the sim). Shared by Sumo and Maze Runner. */
const A_TYPES = "(?:void|int|long|float|double|bool|boolean|byte|char|short|word|size_t|String|uint8_t|uint16_t|uint32_t|int8_t|int16_t|int32_t|unsigned)";
function arduinoToJs(src) {
  let s = src.replace(/\/\*[\s\S]*?\*\//g, "").replace(/\/\/.*$/gm, "");
  s = s.replace(/^\s*#include.*$/gm, "").replace(/^\s*#define\s+(\w+)\s+(.+)$/gm, "const $1 = $2;").replace(/^\s*#\w+.*$/gm, "");
  s = s.replace(/\b(\d+)(?:UL|ul|LU|L|l|U|u)\b/g, "$1").replace(/\b(\d+\.\d*)f\b/g, "$1");
  s = s.replace(new RegExp("^[ \\t]*(?:static\\s+|inline\\s+)*(?:unsigned\\s+)?" + A_TYPES + "(?:\\s+long)?\\s+\\w+\\s*\\([^)]*\\)\\s*;", "gm"), "");   // prototypes
  s = s.replace(new RegExp("^([ \\t]*)(?:static\\s+|inline\\s+)*(?:unsigned\\s+)?" + A_TYPES + "(?:\\s+long)?\\s*[&*]?\\s+(\\w+)\\s*\\(([^)]*)\\)\\s*\\{", "gm"), (m, ind, name, params) => {
    const ps = params.split(",").map((p) => p.trim()).filter((p) => p && p !== "void").map((p) => p.replace(/=.*$/, "").replace(/[&*\[\]]/g, " ").trim().split(/\s+/).pop());
    return ind + "function " + name + "(" + ps.join(", ") + ") {";
  });
  s = s.replace(/strchr\((\w+),\s*([^()]*?(?:\[[^\]]*\])?)\)\s*-\s*\1\b/g, "$1.indexOf($2)");                                       // strchr(s, c) - s
  const topc = (t) => { const o = []; let d = 0, cur = ""; for (const ch of t) { if ("([{".includes(ch)) d++; else if (")]}".includes(ch)) d--; if (ch === "," && d === 0) { o.push(cur); cur = ""; } else cur += ch; } o.push(cur); return o; };
  s = s.replace(/\b((?:const\s+)?(?:unsigned\s+)?(?:int|long|short|byte|uint8_t|uint16_t|uint32_t|int8_t|int16_t|int32_t|size_t|word)(?:\s+long)?\s+)([^;{}]*);/g,
    (m, ty, body) => ty + topc(body).map((d) => { const k = d.indexOf("="); return k > 0 && d.indexOf("/", k) > 0 && !/[\[{"]/.test(d.slice(0, k)) ? d.slice(0, k + 1) + " Math.trunc(" + d.slice(k + 1) + ")" : d; }).join(",") + ";");   // int division
  s = s.replace(/\(((?:[^()]|\([^()]*\))*?)\s*\/\s*(\d+)\)\s*%/g, "Math.trunc(($1) / $2) %");
  s = s.replace(new RegExp("\\((?:unsigned\\s+)?" + A_TYPES + "(?:\\s+long)?\\)\\s*", "g"), "");                                            // casts
  s = s.replace(new RegExp("\\b(?:const\\s+|static\\s+|volatile\\s+|unsigned\\s+|signed\\s+)*" + A_TYPES + "\\b(?:\\s+long)?(?:\\s*\\*)?\\s+(?=[A-Za-z_])", "g"), "let ");
  s = s.replace(/\blet\s+const\s+/g, "let ").replace(/for\s*\(\s*let\s+(\w+)\s*:\s*/g, "for (let $1 of ");                                                                // range for
  const top = (t) => { const o = []; let d = 0, cur = ""; for (const ch of t) { if ("([{".includes(ch)) d++; else if (")]}".includes(ch)) d--; if (ch === "," && d === 0) { o.push(cur); cur = ""; } else cur += ch; } o.push(cur); return o; };
  const arr = (v) => v.replace(/\{/g, "[").replace(/\}/g, "]");
  const decl = (d) => { let m;
    if ((m = d.match(/^(\s*)(\w+)\s*\[([^\]]*)\]\s*\[([^\]]*)\]\s*(?:=\s*([\s\S]*))?$/))) return m[1] + m[2] + " = " + (m[5] ? arr(m[5]) : "__arr2(" + m[3] + ", " + m[4] + ")");
    if ((m = d.match(/^(\s*)(\w+)\s*\[([^\]]*)\]\s*(?:=\s*([\s\S]*))?$/))) return m[1] + m[2] + " = " + (m[4] ? arr(m[4]) : "new Array(" + (m[3] || 0) + ").fill(0)");
    return d; };
  s = s.replace(/\blet\s+([^;]*);/g, (m, body) => "let " + top(body).map(decl).join(",") + ";");                                // arrays in declarations
  s = s.replace(/\b(while|for)\s*\(([^{}]*?)\)\s*\{/g, "$1 ($2) { __tick();").replace(/\bdo\s*\{/g, "do { __tick();");
  return s;
}
/* Arduino helpers every sketch can use; the sim adds its pins, delay, millis ... */
function arduinoBase(out) {
  const ser = { begin() {}, print(x) { out.push(String(x)); }, println(x) { out.push(String(x === undefined ? "" : x) + "\n"); }, available: () => 0, read: () => -1, write() {} };
  return { HIGH: 1, LOW: 0, INPUT: 0, OUTPUT: 1, INPUT_PULLUP: 2, LED_BUILTIN: 13, A0: 14, A1: 15, A2: 16, A3: 17, A4: 18, A5: 19, A6: 20, A7: 21,
    Serial: ser, abs: Math.abs, fabs: Math.abs, labs: Math.abs, fmin: Math.min, fmax: Math.max, sq: (x) => x * x, min: Math.min, max: Math.max, sqrt: Math.sqrt, pow: Math.pow, sin: Math.sin, cos: Math.cos, atan2: Math.atan2, round: Math.round, floor: Math.floor,
    constrain: (v, a, b) => Math.max(a, Math.min(b, v)), map: (v, a, b, c, d) => Math.trunc((v - a) * (d - c) / (b - a) + c),
    strlen: (x) => String(x).length, memset(a, v) { const f = (x) => { for (let i = 0; i < x.length; i++) if (Array.isArray(x[i])) f(x[i]); else x[i] = v; }; f(a); }, sizeof: () => 0,
    random: (a, b) => (b === undefined ? Math.floor(Math.random() * a) : a + Math.floor(Math.random() * (b - a))), randomSeed() {},
    __arr2: (r, c) => Array.from({ length: r }, () => new Array(c).fill(0)), pinMode() {}, tone() {}, noTone() {}, analogWriteFreq() {}, analogWriteResolution() {}, interrupts() {}, noInterrupts() {},
    EEPROM: (() => { const m = {}; return { begin() {}, commit() {}, end() {}, read: (a) => m[a] || 0, write(a, v) { m[a] = v & 255; }, update(a, v) { m[a] = v & 255; } }; })() };
}
/* run setup() once, then loop() until the sim throws its stop signal; time moves only through the api (delay, reads ...) */
function arduinoRun(src, api, idle, wallMs) {
  const names = Object.keys(api), js = arduinoToJs(src);
  const prog = new Function(...names, js + "\n;return {setup: typeof setup === 'function' ? setup : null, loop: typeof loop === 'function' ? loop : null};")(...names.map((k) => api[k]));
  if (!prog.setup && !prog.loop) throw new Error("No setup() or loop() found in your code.");
  const t0 = performance.now();
  if (prog.setup) prog.setup();
  for (;;) { if (prog.loop) prog.loop(); idle(); if (performance.now() - t0 > (wallMs || 8000)) throw new Error("Your code took too long to simulate (a loop that never waits?)."); }
}

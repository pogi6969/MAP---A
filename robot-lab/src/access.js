/* ---------- login and access control (online app only: uses the claude.ai account of whoever opens it) ---------- */
const A = { ok: false, admin: false, me: null, mode: "open", grant: "", grants: {}, visits: {}, peers: [], user: null, db: null, room: null, aboutDone: false, tab: "" };
const $g = (id) => document.getElementById(id), esc = (s) => String(s).replace(/[&<>"']/g, (c) => "&#" + c.charCodeAt(0) + ";");
function gate(msg, kind) { const g = $g("gate"); if (!msg) { g.hidden = true; return; } $g("gateMsg").textContent = msg; g.dataset.kind = kind || ""; g.hidden = !A.aboutDone; }
window.__afterAbout = () => { A.aboutDone = true; decide(); };
window.__onTab = (id) => { A.tab = id; if (A.room) A.room.presence({ tab: id }).catch(() => {}); };
function decide() {
  if (!A.user) return;
  let state = "in";
  if (!A.admin) { if (A.grant === "blocked") state = "blocked"; else if (A.mode === "approve" && A.grant !== "allowed") state = "waiting"; }
  A.ok = state === "in";
  if (A.room) A.room.presence({ state, tab: A.tab, admin: A.admin }).catch(() => {});
  if (state === "blocked") gate("The admin has blocked your access to MR.D SIMULATOR LEGSCI.", "blocked");
  else if (state === "waiting") gate("Waiting for the admin to let you in. This screen opens by itself when you are approved.", "wait");
  else gate("");
}
async function startAccess() {
  if (!(window.claude && typeof window.claude.use === "function")) { $g("who").textContent = "Offline copy"; return; }
  A.aboutDone = false; gate("Signing in…");
  const [user, db, room] = await Promise.all([claude.use("user"), claude.use("db"), claude.use("room")]);
  if (!user || !db) { A.user = null; gate("Sign in to claude.ai to open MR.D SIMULATOR LEGSCI.", "blocked"); $g("gate").hidden = false; return; }
  A.user = user; A.db = db; A.room = room;
  A.me = await user.id();
  A.admin = !!((await user.isOwner()) || (await user.canEdit()));
  const p = (await user.profiles([A.me]))[A.me] || {};
  $g("who").textContent = (p.name || "Signed in") + (A.admin ? " · admin" : "");
  db.doc("settings/access").onSnapshot((s) => { A.mode = s.exists && s.data().mode === "approve" ? "approve" : "open"; decide(); renderAdmin(); }, () => {});
  if (A.me) db.doc("grants/" + A.me).onSnapshot((s) => { A.grant = s.exists ? String(s.data().status || "") : ""; decide(); }, () => {});
  if (room) { room.onPeers((ch) => { A.peers = ch.peers; renderAdmin(); }); }
  decide();
  if (A.me) {                                  // visit log (Contributors and up can write it)
    try { const ref = db.doc("visits/" + A.me), g = await ref.get(), now = Date.now(), d = g.exists ? g.data() : {};
      await ref.set({ first: d.first || now, last: now, opens: (d.opens || 0) + 1 }); } catch (e) { /* view-only: shown live through presence only */ }
  }
  if (A.admin) {
    $g("adminBtn").hidden = false;
    db.collection("grants").onSnapshot((s) => { A.grants = {}; s.docs.forEach((d) => { A.grants[d.id] = d.data(); }); renderAdmin(); }, () => {});
    db.collection("visits").onSnapshot((s) => { A.visits = {}; s.docs.forEach((d) => { A.visits[d.id] = d.data(); }); renderAdmin(); }, () => {});
  }
}
const ago = (t) => { if (!t) return "-"; const s = Math.round((Date.now() - t) / 1000); return s < 60 ? "just now" : s < 3600 ? Math.round(s / 60) + " min ago" : s < 86400 ? Math.round(s / 3600) + " h ago" : Math.round(s / 86400) + " d ago"; };
const TABS = { line: "Line Sim", maze: "Maze Runner", auto: "Auto Coder", husky: "Husky Maze Coder", spikemaze: "SPIKE Maze Coder", spikeline: "SPIKE Line Coder", viper: "Viper Control" };
async function renderAdmin() {
  if (!A.admin || $g("admin").hidden) return;
  $g("modeOpen").checked = A.mode === "open"; $g("modeApprove").checked = A.mode === "approve";
  const live = {}; for (const p of A.peers) if (p.kind === "viewer" && p.by) { const o = live[p.by] || { n: 0 }; o.n++; o.p = p.presence || {}; live[p.by] = o; }
  const ids = [...new Set([...Object.keys(live), ...Object.keys(A.visits), ...Object.keys(A.grants)])];
  const prof = ids.length ? await A.user.profiles(ids) : {};
  const rank = (id) => (live[id] ? 0 : 1);
  ids.sort((a, b) => rank(a) - rank(b) || ((A.visits[b] || {}).last || 0) - ((A.visits[a] || {}).last || 0));
  $g("liveCount").textContent = Object.keys(live).length + " online now · " + ids.length + " people";
  $g("people").innerHTML = ids.map((id) => {
    const L = live[id], v = A.visits[id] || {}, g = (A.grants[id] || {}).status || "", isMe = id === A.me, adm = L && L.p.admin;
    const st = adm ? "admin" : g === "blocked" ? "blocked" : g === "allowed" ? "allowed" : A.mode === "approve" ? "waiting" : "open";
    const name = (prof[id] && prof[id].name) || "Someone";
    return '<li><span class="dot' + (L ? " on" : "") + '" title="' + (L ? "online" : "offline") + '"></span><div class="pi"><b>' + esc(name) + (isMe ? " (you)" : "") + '</b><small>' +
      (L ? "Online · " + esc(TABS[L.p.tab] || "About screen") + (L.n > 1 ? " · " + L.n + " tabs" : "") : "Last seen " + ago(v.last)) + (v.opens ? " · opened " + v.opens + "×" : "") +
      '</small></div><span class="pill ' + st + '">' + st + "</span>" +
      (isMe || adm ? "" : '<span class="acts"><button type="button" data-a="allowed" data-id="' + esc(id) + '"' + (g === "allowed" ? " disabled" : "") + '>Allow</button><button type="button" data-a="blocked" data-id="' + esc(id) + '"' + (g === "blocked" ? " disabled" : "") + '>Block</button></span>') + "</li>";
  }).join("") || "<li><small>Nobody yet. Share the app link from the Share menu.</small></li>";
}
$g("adminBtn").addEventListener("click", () => { $g("admin").hidden = false; renderAdmin(); });
$g("adminClose").addEventListener("click", () => { $g("admin").hidden = true; });
$g("people").addEventListener("click", async (e) => { const b = e.target.closest("button[data-a]"); if (!b || !A.db) return; b.disabled = true;
  try { await A.db.doc("grants/" + b.dataset.id).set({ status: b.dataset.a, at: Date.now() }); } catch (err) { alert("Could not save: " + (err && err.code || err)); } });
["modeOpen", "modeApprove"].forEach((id) => $g(id).addEventListener("change", async () => { if (!A.db) return;
  try { await A.db.doc("settings/access").set({ mode: $g("modeApprove").checked ? "approve" : "open", at: Date.now() }); } catch (err) { alert("Could not save: " + (err && err.code || err)); } }));
setInterval(() => { if (!$g("admin").hidden) renderAdmin(); }, 30000);
startAccess();

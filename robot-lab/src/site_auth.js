/* ---------- website login (Firebase): sign up, log in, live admin list, allow / block / terminate ---------- */
const SITE = { on: !!(window.FIREBASE_CONFIG && window.FIREBASE_CONFIG.apiKey), fb: null, user: null, me: null, admin: false, mode: "open", users: {}, beat: 0, unsub: [] };
const FBV = "https://www.gstatic.com/firebasejs/10.12.2/";
const $s = (id) => document.getElementById(id);
function siteGate(msg, kind, form) {
  $s("siteForm").hidden = !form; $s("siteOut").hidden = form || !SITE.user; $s("gateAdmin").hidden = true;
  if (!msg && !form) { $s("gate").hidden = true; return; }
  $s("gateMsg").textContent = msg || ""; $s("gate").dataset.kind = kind || ""; $s("gate").hidden = !A.aboutDone;
}
function siteDecide() {
  const u = SITE.me;
  if (!SITE.user) { siteGate(SITE.ended ? "The admin has ended your access to MR.D SIMULATOR LEGSCI." : "Log in or create an account to use MR.D SIMULATOR LEGSCI.", SITE.ended ? "blocked" : "", true); return; }
  if (!u) { siteGate("Your account was removed by the admin.", "blocked"); return; }
  if (SITE.admin) { siteGate(""); return; }
  if (u.status === "blocked") { siteGate("The admin has ended your access to MR.D SIMULATOR LEGSCI.", "blocked"); return; }
  if (SITE.mode === "approve" && u.status !== "allowed") { siteGate("Account made. Waiting for the admin to let you in: this screen opens by itself when you are approved.", "wait"); return; }
  siteGate("");
}
async function siteStart() {
  A.site = true; $s("gateAdmin").hidden = true;
  siteGate("Loading…", "");
  const [app, au, fs] = await Promise.all([import(FBV + "firebase-app.js"), import(FBV + "firebase-auth.js"), import(FBV + "firebase-firestore.js")]);
  const fapp = app.initializeApp(window.FIREBASE_CONFIG), auth = au.getAuth(fapp), db = fs.getFirestore(fapp);
  SITE.fb = { au, fs, auth, db };
  fs.onSnapshot(fs.doc(db, "settings", "access"), (s) => { SITE.mode = s.exists() && s.data().mode === "approve" ? "approve" : "open"; siteDecide(); siteRender(); }, () => {});
  au.onAuthStateChanged(auth, async (user) => {
    SITE.unsub.forEach((f) => f()); SITE.unsub = []; clearInterval(SITE.beat);
    SITE.user = user; SITE.me = null; SITE.admin = false; $s("signOutBtn").hidden = !user;
    if (!user) { $s("who").textContent = ""; siteDecide(); return; }
    const ref = fs.doc(db, "users", user.uid);
    try { SITE.admin = (await fs.getDoc(fs.doc(db, "admins", user.uid))).exists(); } catch (e) { SITE.admin = false; }
    try {
      const g = await fs.getDoc(ref);
      if (!g.exists()) await fs.setDoc(ref, { name: user.displayName || "", email: user.email || "", status: "pending", created: Date.now(), lastSeen: Date.now(), opens: 1, tab: A.tab || "" });
      else await fs.updateDoc(ref, { lastSeen: Date.now(), opens: (g.data().opens || 0) + 1 });
    } catch (e) { /* blocked by rules = removed */ }
    $s("who").textContent = (user.displayName || user.email) + (SITE.admin ? " · admin" : "");
    SITE.unsub.push(fs.onSnapshot(ref, (s) => { SITE.me = s.exists() ? s.data() : null; siteDecide(); if (SITE.me && SITE.me.status === "blocked" && !SITE.admin) { SITE.ended = true; au.signOut(auth).catch(() => {}); } }, () => { SITE.me = null; siteDecide(); }));
    if (SITE.admin) SITE.unsub.push(fs.onSnapshot(fs.collection(db, "users"), (s) => { SITE.users = {}; s.forEach((d) => { SITE.users[d.id] = d.data(); }); siteRender(); }, () => {}));
    SITE.beat = setInterval(() => { if (SITE.me) fs.updateDoc(ref, { lastSeen: Date.now(), tab: A.tab || "" }).catch(() => {}); }, 60000);
  });
}
async function siteSubmit(e) {
  e.preventDefault(); const { au, auth } = SITE.fb || {}; if (!au) return;
  const signup = $s("siteForm").dataset.mode === "signup", email = $s("sEmail").value.trim(), pw = $s("sPw").value, name = $s("sName").value.trim();
  $s("sMsg").textContent = signup ? "Creating your account…" : "Logging in…";
  try {
    if (signup) {
      if (!name) { $s("sMsg").textContent = "Type your name."; return; }
      const c = await au.createUserWithEmailAndPassword(auth, email, pw); await au.updateProfile(c.user, { displayName: name });
      $s("who").textContent = name;
    } else { SITE.ended = false; await au.signInWithEmailAndPassword(auth, email, pw); }
    $s("sMsg").textContent = ""; $s("sPw").value = ""; siteMode(false);
  } catch (err) {
    const c = (err && err.code) || "";
    $s("sMsg").textContent = /invalid-credential|wrong-password|user-not-found/.test(c) ? "Wrong email or password." : /email-already/.test(c) ? "That email already has an account: log in." :
      /weak-password/.test(c) ? "Use at least 6 characters for the password." : /invalid-email/.test(c) ? "That email address is not valid." : /too-many/.test(c) ? "Too many tries. Wait a minute." : "Could not sign in (" + c + ").";
  }
}
function siteMode(signup) {
  const f = $s("siteForm"); f.dataset.mode = signup ? "signup" : "login"; $s("sNameRow").hidden = !signup;
  $s("sGo").textContent = signup ? "Create account" : "Log in"; $s("sSwitch").textContent = signup ? "I already have an account" : "Create an account"; $s("sMsg").textContent = "";
  $s("sPw").autocomplete = signup ? "new-password" : "current-password";
}
async function siteRender() {
  if (!SITE.admin || $s("admin").hidden) return;
  $s("admNote").hidden = true; $s("modeOpen").disabled = $s("modeApprove").disabled = false;
  $s("modeOpen").checked = SITE.mode === "open"; $s("modeApprove").checked = SITE.mode === "approve";
  const ids = Object.keys(SITE.users), now = Date.now(), on = (u) => now - (u.lastSeen || 0) < 150000;
  ids.sort((a, b) => (on(SITE.users[b]) - on(SITE.users[a])) || ((SITE.users[b].lastSeen || 0) - (SITE.users[a].lastSeen || 0)));
  $s("liveCount").textContent = ids.filter((i) => on(SITE.users[i])).length + " online now · " + ids.length + " accounts";
  $s("people").innerHTML = ids.map((id) => {
    const u = SITE.users[id], me = SITE.user && id === SITE.user.uid, st = me ? "admin" : u.status === "blocked" ? "blocked" : u.status === "allowed" ? "allowed" : SITE.mode === "approve" ? "waiting" : "open";
    return '<li><span class="dot' + (on(u) ? " on" : "") + '"></span><div class="pi"><b>' + esc(u.name || "No name") + (me ? " (you)" : "") + "</b><small>" + esc(u.email || "") + " · " +
      (on(u) ? "Online · " + esc(TABS[u.tab] || "About screen") : "Last seen " + ago(u.lastSeen)) + " · opened " + (u.opens || 0) + "×</small></div><span class=\"pill " + st + "\">" + st + "</span>" +
      (me ? "" : '<span class="acts"><button type="button" data-s="allowed" data-id="' + esc(id) + '"' + (u.status === "allowed" ? " disabled" : "") + '>Allow</button><button type="button" data-s="blocked" data-id="' + esc(id) + '"' + (u.status === "blocked" ? " disabled" : "") +
        '>Block</button><button type="button" data-s="delete" data-id="' + esc(id) + '">Terminate</button></span>') + "</li>";
  }).join("") || "<li><small>No accounts yet. Share the website link: people press Create an account.</small></li>";
}
window.__siteAdminOpen = () => { if (!SITE.admin) return false; $s("admin").hidden = false; siteRender(); return true; };
if (SITE.on) {
  $s("siteForm").addEventListener("submit", siteSubmit);
  $s("sSwitch").addEventListener("click", () => siteMode($s("siteForm").dataset.mode !== "signup"));
  $s("sForgot").addEventListener("click", async () => { const em = $s("sEmail").value.trim(); if (!em) { $s("sMsg").textContent = "Type your email first."; return; }
    try { await SITE.fb.au.sendPasswordResetEmail(SITE.fb.auth, em); $s("sMsg").textContent = "Password reset email sent."; } catch (e) { $s("sMsg").textContent = "Could not send the email."; } });
  const out = () => SITE.fb && SITE.fb.au.signOut(SITE.fb.auth);
  $s("siteOut").addEventListener("click", out); $s("signOutBtn").addEventListener("click", out);
  $s("people").addEventListener("click", async (e) => {
    const b = e.target.closest("button[data-s]"); if (!b || !SITE.admin) return; const { fs, db } = SITE.fb, ref = fs.doc(db, "users", b.dataset.id);
    if (b.dataset.s === "delete" && !confirm("Terminate this account? They are signed out at once and cannot get back in.")) return;
    b.disabled = true;
    try { await fs.updateDoc(ref, { status: b.dataset.s === "delete" ? "blocked" : b.dataset.s, terminated: b.dataset.s === "delete" }); } catch (err) { alert("Could not save: " + (err.code || err)); }
  }, true);
  ["modeOpen", "modeApprove"].forEach((id) => $s(id).addEventListener("change", async () => { if (!SITE.admin) return;
    try { await SITE.fb.fs.setDoc(SITE.fb.fs.doc(SITE.fb.db, "settings", "access"), { mode: $s("modeApprove").checked ? "approve" : "open", at: Date.now() }); } catch (err) { alert("Could not save: " + (err.code || err)); } }), true);
  siteMode(false);
  setInterval(() => { if (!$s("admin").hidden) siteRender(); }, 30000);
}

#!/usr/bin/env python3
"""Builds MR.D SIMULATOR LEGSCI.
  robot-lab/apps/*.html          one page per tool
  robot-lab/robot_lab.html       every tool in one offline file (open it in Chrome / Edge)
  --artifact DIR                 also writes DIR/index.html (body format) for publishing
"""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rd = lambda p: open(os.path.join(ROOT, p), encoding='utf-8').read()
def wr(p, t):
    p = os.path.join(ROOT, p); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w', encoding='utf-8').write(t)
def cut(s, a, b):
    i = s.index(a); return s[i:s.index(b, i)]

subprocess.run([sys.executable, os.path.join(ROOT, 'robot-lab/src/make_line_sim.py')], check=True, stdout=subprocess.DEVNULL)
husky = rd('pybricks-maze/tools/husky_coder.src.html')
ARDJS = rd('robot-lab/src/arduino_js.js')
PYJS = cut(rd('robot-lab/src/line_sim.src.html'), 'function __t(v)', '/* ---------------- example programs')
spike_tpl = rd('robot-lab/src/maze_runner_spike_template.py')
cam_cls = cut(spike_tpl, 'class HuskyLens:', 'class NoCamera:').rstrip() + '''

    def line_mode(self):
        return self.cmd(0x2D, bytes([3, 0])) == 0x2E              # 3 = Line Tracking

    def arrows(self):
        """[(id, x_tail, y_tail, x_head, y_head)] in pixels, None = no answer"""
        self._send(0x22)
        r = self._frame()
        if not r or r[0] != 0x29 or len(r[1]) < 2:
            return None
        out = []
        for _ in range(r[1][0] | (r[1][1] << 8)):
            f = self._frame()
            if not f or len(f[1]) < 10:
                break
            v = [f[1][i] | (f[1][i + 1] << 8) for i in range(0, 10, 2)]
            out.append((v[4], v[0], v[1], v[2], v[3]))
        return out
'''
maze = (rd('robot-lab/src/maze_runner.src.html')
        .replace('/*@@ARDUINO@@*/', ARDJS).replace('/*@@PY@@*/', PYJS)
        .replace('/*@@CSS@@*/', cut(husky, '<style>', '</style>')[7:])
        .replace('/*@@MODEL@@*/', cut(husky, 'function grid(C, R) {', 'function pathInfo(p) {'))
        .replace('/*@@DETECT@@*/', cut(husky, 'function otsu(g) {', 'function setImage(src) {'))
        .replace('/*@@ZIP@@*/', cut(husky, 'function crc32(bytes) {', 'window.__huskyMaze'))
        .replace('@@PRO@@', rd('robot-lab/src/maze_runner_template.ino'))
        .replace('@@SPIKE@@', spike_tpl))
line = rd('robot-lab/src/line_sim.src.html').replace('@@HUSKYCLASS@@', cam_cls)
assert '</script' not in spike_tpl and '@@' not in maze and '@@' not in line

SHIM = '<script>try{if(!window.claude&&window.parent!==window&&window.parent.claude)window.claude=window.parent.claude}catch(e){}</script>'
def page(body):
    if body.lstrip().lower().startswith('<!doctype'):
        return body.replace('<head>', '<head>' + SHIM, 1)
    return ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            + SHIM + '</head><body>\n' + body + '\n</body></html>\n')
AUTO = rd('robot-lab/src/auto_coder.src.html').replace('@@ENGINE@@', json.dumps(page(line)).replace('</', '<\\/')).replace('@@MAZE@@', json.dumps(page(maze)).replace('</', '<\\/'))
def auto(kind):
    t = AUTO.replace('@@KIND@@', kind)
    if kind == 'line':
        return t.replace('<title>Auto Coder</title>', '<title>Line Auto Coder</title>').replace('<h1>Auto Coder</h1>', '<h1>Line Auto Coder</h1>').replace('Upload track or maze', 'Upload line track')
    return t.replace('<title>Auto Coder</title>', '<title>Maze Auto Coder</title>').replace('<h1>Auto Coder</h1>', '<h1>Maze Auto Coder</h1>').replace('Upload track or maze', 'Upload maze')
# (id, group, sub-tab name, tooltip, page)
APPS = [
    ('line', 'Line Simulator', 'Simulator', 'Line tracks: LineaViper, MOTION 2350 Pro, SPIKE', line),
    ('huskyline', 'Line Simulator', 'HuskyLens line tracer', 'SPIKE + HuskyLens line tracking: simulator and code generator',
     line.replace('<title>Robot Line Sim</title>', '<title>HuskyLens Line Tracer</title><script>window.__HUSKY_LINE=1</script>')
         .replace('<h1>Robot Line Sim</h1>', '<h1>HuskyLens Line Tracer</h1>')),
    ('spikeline', 'Line Simulator', 'SPIKE line coder', 'SPIKE Prime line coder (beta)', rd('pybricks-line/line_coder.html')),
    ('viper', 'Line Simulator', 'Viper Wi-Fi', 'LineaViper Wi-Fi control panel', rd('linea-viper-web/index.html')),
    ('maze', 'Maze Simulator', 'Maze Runner', 'MOTION 2350 Pro · SPIKE + HuskyLens', maze),
    ('husky', 'Maze Simulator', 'HuskyLens maze coder', 'SPIKE + HuskyLens maze coder', rd('pybricks-maze/husky_maze_coder.html')),
    ('spikemaze', 'Maze Simulator', 'SPIKE maze coder', 'SPIKE Prime maze coder', rd('pybricks-maze/maze_coder.html')),
    ('sumo', 'Sumo Simulator', '', 'Sumo: Predator, Predator 500, DRACOBOT; 1v1 to 4-robot battles; URC10 code', rd('robot-lab/src/sumo.src.html').replace('/*@@ARDUINO@@*/', ARDJS).replace('/*@@CSS@@*/', cut(husky, '<style>', '</style>')[7:]).replace('/*@@ZIP@@*/', cut(husky, 'function crc32(bytes) {', 'window.__huskyMaze')).replace('@@TPL@@', rd('robot-lab/src/sumo_template.ino')).replace('@@PREDATOR@@', rd('robot-lab/assets/predator_outline.json'))),
    ('autoline', 'Line Auto Coder', '', 'Upload a line track, get the fastest code', auto('line')),
    ('automaze', 'Maze Auto Coder', '', 'Upload a maze, get the fastest code', auto('maze')),
]
for key, grp, name, sub, body in APPS:
    wr('robot-lab/apps/%s.html' % key, page(body))

HUB_CSS = '''
:root{--bg:#EEF1F4;--panel:#fff;--ink:#141A21;--muted:#59636F;--line:#D3D9E0;--accent:#D4261C;--accent-ink:#fff;
--f-h:"Space Grotesk","Segoe UI",system-ui,sans-serif;--f-b:"Inter","Segoe UI",system-ui,sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0E1216;--panel:#161C22;--ink:#E5EAEF;--muted:#97A3AF;--line:#2B3540;--accent:#F0483E;--accent-ink:#1A0605;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0E1216;--panel:#161C22;--ink:#E5EAEF;--muted:#97A3AF;--line:#2B3540;--accent:#F0483E;--accent-ink:#1A0605;color-scheme:dark}
*{box-sizing:border-box}html,body{height:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.4 var(--f-b);display:flex;flex-direction:column}
.top{display:flex;flex-wrap:wrap;align-items:center;gap:8px 16px;padding:10px max(16px,env(safe-area-inset-left,0px));background:var(--panel);border-bottom:1px solid var(--line)}
.brand{font:700 18px/1 var(--f-h);letter-spacing:.02em;white-space:nowrap}.brand span{color:var(--accent)}
nav{display:flex;flex-wrap:wrap;gap:4px;max-width:100%}
nav button{font:600 13px/1 var(--f-b);border:1px solid transparent;background:transparent;color:var(--muted);padding:9px 12px;border-radius:8px;cursor:pointer;white-space:nowrap;text-align:left}
nav button small{display:block;font-weight:500;font-size:11px;color:var(--muted)}
nav button[aria-selected="true"]{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
nav button[aria-selected="true"] small{color:var(--accent-ink);opacity:.85}
nav button:hover{color:var(--ink);background:color-mix(in srgb,var(--ink) 7%,transparent)}
nav button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
main{flex:1;position:relative;min-height:0}
iframe{position:absolute;inset:0;width:100%;height:100%;border:0;background:var(--bg)}

.brand{display:flex;align-items:center;gap:10px}.brand img{width:40px;height:40px;border-radius:50%;box-shadow:0 2px 10px rgba(0,0,0,.35)}
.aboutBtn{margin-left:auto;font:600 13px var(--f-b);border:1px solid var(--line);background:var(--panel);color:var(--ink);padding:8px 12px;border-radius:9px;cursor:pointer}
.ov{position:fixed;inset:0;z-index:50;background:#140c0c;color:#F6E9D8;display:flex;flex-direction:column;font-family:var(--f-b)}
.ov[hidden]{display:none}
.ovb{flex:1;overflow:auto;padding:28px max(16px,4vw);display:grid;grid-template-columns:minmax(0,320px) minmax(0,1fr);gap:36px;max-width:1200px;margin:0 auto;width:100%}
@media (max-width:760px){.ovb{grid-template-columns:minmax(0,1fr);gap:18px}}
.pics{display:flex;flex-direction:column;gap:24px}
@media (max-width:760px){.pics{flex-direction:row}.pics .logo{width:calc(50% - 12px)}}
.ovb .logo{width:100%;aspect-ratio:1;border-radius:28px;object-fit:cover;box-shadow:0 14px 40px rgba(0,0,0,.6)}
.ey{font:600 12px/1 ui-monospace,Consolas,monospace;letter-spacing:.16em;text-transform:uppercase;color:#E9C7A0;margin:0 0 10px}
.ov h1{font:700 clamp(30px,4.6vw,46px)/1.05 var(--f-h);margin:0;color:#FBEBD6;letter-spacing:-.01em}
.ov .lede{color:#D9C3AB;margin:14px 0 0;max-width:62ch;font-size:16px;line-height:1.55}
.ov hr{border:0;border-top:2px solid #F6E9D8;margin:18px 0 16px}
.who{display:flex;gap:16px;align-items:center;background:#33221a;border-left:4px solid #E9B44C;border-radius:6px;padding:14px 16px}
.who img{width:96px;height:96px;border-radius:14px;object-fit:cover;flex:none}
.who b{display:block;font:800 26px/1.15 var(--f-h);color:#FBEBD6}
.tag{display:inline-block;margin-top:8px;background:#E9B44C;color:#2A1708;font:600 12px/1 ui-monospace,Consolas,monospace;letter-spacing:.1em;text-transform:uppercase;padding:7px 9px;border-radius:5px}
.facts{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 24px;margin-top:6px}
@media (max-width:520px){.facts{grid-template-columns:minmax(0,1fr)}}
.facts div{border-bottom:1px solid #3a2a24;padding:14px 0}.facts .wide{grid-column:1/-1}
.facts p{margin:0;font-weight:600;color:#FBEBD6;line-height:1.45}.facts ul{margin:0;padding-left:18px;color:#E6D3BE;line-height:1.55}
.ovf{display:flex;align-items:center;gap:24px;padding:16px max(16px,4vw);border-top:1px solid #3a2a24}
.bar{flex:1;height:4px;background:#3a2a24;border-radius:2px;overflow:hidden}.bar i{display:block;height:100%;width:0;background:#E9B44C}
.go{font:600 16px var(--f-b);background:#B71C25;color:#fff;border:0;border-radius:8px;padding:14px 24px;cursor:pointer}
.go:focus-visible,.aboutBtn:focus-visible{outline:2px solid #E9B44C;outline-offset:2px}
@media (prefers-reduced-motion:no-preference){.bar i{transition:width 2.4s linear}}\n:root[data-theme=light]{--bg:#EEF1F4;--panel:#fff;--ink:#141A21;--muted:#59636F;--line:#D3D9E0;--accent:#D4261C;--accent-ink:#fff;color-scheme:light}\n.themes{display:inline-flex;border:1px solid var(--line);border-radius:9px;padding:2px;gap:2px;background:var(--bg)}\n.themes button{font:600 12px/1 var(--f-b);border:0;background:transparent;color:var(--muted);padding:7px 10px;border-radius:7px;cursor:pointer}\n.themes button[aria-pressed=true]{background:var(--accent);color:var(--accent-ink)}.themes button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}\nbody.dave .top{background:rgba(22,12,12,.78);backdrop-filter:blur(6px)}body.dave .subnav{background:rgba(12,7,7,.6)}body.dave iframe{background:transparent}
.whoami{font-size:12.5px;color:var(--muted);margin-left:auto}.whoami+.aboutBtn{margin-left:0}\n.subnav{display:flex;flex-wrap:wrap;gap:4px;padding:6px max(16px,env(safe-area-inset-left,0px));background:var(--bg);border-bottom:1px solid var(--line)}.subnav[hidden]{display:none}\n.subnav button{font:500 12.5px/1 var(--f-b);border:0;background:transparent;color:var(--muted);padding:7px 10px;border-radius:7px;cursor:pointer}\n.subnav button[aria-selected=true]{background:var(--panel);color:var(--ink);box-shadow:0 1px 2px rgba(0,0,0,.15)}.subnav button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
#pwd{z-index:70}.gate{z-index:60;align-items:center;justify-content:center}.gbox{max-width:460px;text-align:center;padding:24px}.gbox img{width:160px;height:160px;border-radius:50%;box-shadow:0 10px 30px rgba(0,0,0,.6)}
.gbox h1{font-size:30px;margin:18px 0 10px}.gbox p{color:#E6D3BE;font-size:16px;line-height:1.5}.gate[data-kind=blocked] .gbox p{color:#FCA5A5}
.adm{z-index:55;align-items:center}.abox{width:min(760px,100%);overflow:auto;padding:24px max(16px,3vw);display:flex;flex-direction:column;gap:14px}
.ahead{display:flex;justify-content:space-between;align-items:center;gap:12px}.ahead h2{font:700 26px var(--f-h);margin:0}
.modes{border:1px solid #3a2a24;border-radius:10px;padding:10px 14px;display:flex;flex-direction:column;gap:8px}.modes legend{color:#E9C7A0;font-size:13px;padding:0 6px}.modes input{accent-color:#E9B44C;margin-right:8px}
.people{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px}.people li{display:flex;align-items:center;gap:12px;background:#1d1413;border:1px solid #3a2a24;border-radius:10px;padding:10px 12px;flex-wrap:wrap}
.people .pi{flex:1;min-width:160px}.people b{display:block;color:#FBEBD6}.people small{color:#C9B39C}
.dot{width:10px;height:10px;border-radius:50%;background:#5b4a44;flex:none}.dot.on{background:#4ADE80;box-shadow:0 0 8px #4ADE80}
.pill{font:600 11px ui-monospace,Consolas,monospace;text-transform:uppercase;letter-spacing:.08em;padding:5px 8px;border-radius:5px;background:#3a2a24;color:#F6E9D8}
.pill.allowed,.pill.open{background:#14532d;color:#bbf7d0}.pill.blocked{background:#7f1d1d;color:#fecaca}.pill.waiting{background:#78350f;color:#fde68a}.pill.admin{background:#E9B44C;color:#2A1708}
.acts{display:flex;gap:6px}.acts button{font:600 13px var(--f-b);border:1px solid #3a2a24;background:#120b0b;color:#F6E9D8;border-radius:7px;padding:7px 11px;cursor:pointer}.acts button:disabled{opacity:.4;cursor:default}
.note{color:#C9B39C;font-size:13px;margin:0}\n.sform{display:flex;flex-direction:column;gap:12px;text-align:left;margin-top:8px}.sform label{display:flex;flex-direction:column;gap:5px;font-size:13px;color:#E9C7A0}\n.sform input{font:500 16px var(--f-b);padding:11px 13px;border-radius:9px;border:1px solid #3a2a24;background:#1d1413;color:#F6E9D8}.sform #sMsg{margin:0;min-height:1.2em;font-size:14px;color:#FCA5A5}\n.slinks{display:flex;justify-content:space-between;gap:10px}.slinks button{border:0;background:none;color:#E9B44C;font:600 13px var(--f-b);cursor:pointer;padding:6px 0}.slinks button:focus-visible{outline:2px solid #E9B44C}\n.share{border:1px solid #3a2a24;border-radius:10px;padding:12px 14px;background:#1d1413}.share h3{margin:0 0 8px;font:700 16px var(--f-h);color:#FBEBD6}\n.share ol{margin:8px 0 0;padding-left:20px;color:#E6D3BE;font-size:13.5px;line-height:1.55}\n.lnk{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:6px 0}.lnk span{width:100%;font-size:12px;color:#C9B39C}.lnk code{flex:1;min-width:0;overflow-wrap:anywhere;font:12.5px ui-monospace,Consolas,monospace;color:#FBEBD6;background:#120b0b;border:1px solid #3a2a24;border-radius:6px;padding:7px 9px}\n.lnk button{font:600 13px var(--f-b);border:1px solid #3a2a24;background:#B71C25;color:#fff;border-radius:7px;padding:8px 12px;cursor:pointer}
'''
import base64
b64 = lambda p: 'data:image/jpeg;base64,' + base64.b64encode(open(os.path.join(ROOT, p), 'rb').read()).decode()
LOGO, CODER, BG = b64('robot-lab/assets/logo.jpg'), b64('robot-lab/assets/coder.jpg'), b64('robot-lab/assets/bg.jpg')
ABOUT = ('<div class="ov" id="about" role="dialog" aria-modal="true" aria-labelledby="abT" hidden><div class="ovb">'
  '<div class="pics"><img class="logo" src="' + LOGO + '" alt="LEGASCI Robo Warriors Robotics Team logo"><img class="logo" src="' + CODER + '" alt="Dave Justin Ll. De Asis"></div><div>'
  '<p class="ey">About the app</p><h1 id="abT">MR.D SIMULATOR LEGSCI</h1>'
  '<p class="lede">A robot coding simulator for students: write the same code you upload to the real robot, test it on virtual line tracks and mazes, and fix it before you touch the hardware. Upload a photo of your mat or maze and it is straightened, cropped and sized to fit your robot.</p><hr>'
  '<p class="ey">Coder and builder</p><div class="who"><div><b>Dave Justin Ll. De Asis</b>'
  '<span class="tag">Coder and builder of the simulation</span></div></div>'
  '<div class="facts"><div class="wide"><p class="ey">What it does</p><ul>'
  '<li><b>Line Sim</b>: LineaViper (4/8/16 sensors), MOTION 2350 Pro (Arduino, 1 to 8 IR sensors) and SPIKE Prime (Pybricks, 1 to 4 colour sensors or a HuskyLens).</li>'
  '<li><b>Maze Runner</b>: maze from a photo, drag and turn the robot, live ultrasonic readings, auto-calibration, flood-fill simulation, Arduino or Pybricks code.</li>'
  '<li><b>Auto Coder</b>: upload a line track or maze for any robot; it test-drives many settings and writes the fastest program.</li>'
  '<li><b>Sumo Simulator</b>: PREDATOR, PREDATOR 500 and DRACOBOT in 1v1 to 4-robot battles (1 kg, 500 g, 100 g), motor rpm and sensors; Arduino code for the Cytron URC10.</li>'
  '<li><b>Coders</b>: SPIKE maze, HuskyLens maze and SPIKE line programs, plus the Viper Wi-Fi control panel.</li></ul></div>'
  '<div><p class="ey">Team</p><p>LEGASCI Robo Warriors Robotics Team</p></div><div><p class="ey">School</p><p>Legazpi City Science High School, Legazpi City, Albay</p></div>'
  '</div></div></div><div class="ovf"><div class="bar"><i></i></div><button type="button" class="go" id="go">Continue</button></div></div>\n')
PWD = ('<div class="ov gate" id="pwd" role="dialog" aria-modal="true" aria-labelledby="pwdT" hidden><form class="gbox" id="pwdForm"><h1 id="pwdT">Admin login</h1>'
  '<input id="pwdIn" type="password" autocomplete="current-password" placeholder="Admin password" aria-label="Admin password" class="pwin">'
  '<p id="pwdMsg"></p><div class="pwbtns"><button type="button" class="aboutBtn" id="pwdCancel">Cancel</button><button class="go" type="submit">Log in</button></div></form></div>')
GATE = PWD + ('<div class="ov gate" id="gate" role="dialog" aria-modal="true" aria-labelledby="gateT" hidden><div class="gbox"><img src="' + LOGO + '" alt="">'
  '<h1 id="gateT">MR.D SIMULATOR LEGSCI</h1><p id="gateMsg"></p><button type="button" class="go" id="gateAdmin" hidden>Admin login</button>'
  '<form id="siteForm" class="sform" hidden><label id="sNameRow" hidden>Name<input id="sName" autocomplete="name"></label><label>Email<input id="sEmail" type="email" autocomplete="email" required></label>'
  '<label>Password<input id="sPw" type="password" autocomplete="current-password" required minlength="6"></label><p id="sMsg" role="status"></p><button class="go" id="sGo" type="submit">Log in</button>'
  '<div class="slinks"><button type="button" id="sSwitch">Create an account</button><button type="button" id="sForgot">Forgot password</button></div></form>'
  '<button type="button" class="aboutBtn" id="siteOut" hidden>Sign out</button></div></div>'
  '<div class="ov adm" id="admin" role="dialog" aria-modal="true" aria-labelledby="admT" hidden><div class="abox"><div class="ahead"><h2 id="admT">Admin: access</h2><button type="button" class="go" id="adminClose">Close</button></div>'
  '<fieldset class="modes"><legend>Who can open the app</legend><label><input type="radio" name="amode" id="modeOpen"> Everyone the link is shared with</label>'
  '<label><input type="radio" name="amode" id="modeApprove"> Only people I approve</label></fieldset>'
  '<section class="share"><h3>Share the app</h3>'
  '<div class="lnk"><span>Online app (sign-in, live list, allow/block)</span><code id="lnkApp">https://claude.ai/artifact/FkyaUHYkohYUhMF7Lncr8J</code><button type="button" data-copy="lnkApp">Copy</button></div>'
  '<div class="lnk"><span>Website (opens with the admin password)</span><code id="lnkWeb">https://pogi6969.github.io/MR.D-ROBOT-SIMULATOR-LEGSCI/</code><button type="button" data-copy="lnkWeb">Copy</button></div>'
  '<ol><li>Open the online app in claude.ai and press <b>Share</b> at the top right.</li><li>Add people by email (or turn on link sharing): <b>Contributor</b> for students, <b>Editor</b> only for helpers who may allow and block.</li>'
  '<li>Send them the online link. New people show up below: press <b>Allow</b> (when "Only people I approve" is on) or <b>Block</b>.</li></ol></section>'
  '<p class="ey" id="liveCount"></p><ul class="people" id="people"></ul>'
  '<p class="note" id="admNote" hidden></p><p class="note">Live list from the open app. Block takes effect at once on their screen. To remove someone completely, also take them off in the Share menu.</p></div></div>\n')
def hub(apps_js, title_tag=True):
    return ((('<title>MR.D SIMULATOR LEGSCI</title>\n') if title_tag else '') +
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Space+Grotesk:wght@500;700&display=swap">\n'
        '<style>' + HUB_CSS + '</style><style id="mrdTheme"></style>\n'
        '<header class="top"><div class="brand"><img src="' + LOGO + '" alt="LEGASCI Robo Warriors logo"><div>MR.D <span>SIMULATOR</span> LEGSCI</div></div><nav role="tablist" id="tabs" aria-label="Tools"></nav><span class="whoami" id="who"></span><div class="themes" role="group" aria-label="Theme"><button type="button" data-t="light">Light</button><button type="button" data-t="dark">Dark</button><button type="button" data-t="dave">Dave</button></div><button type="button" class="aboutBtn" id="signOutBtn" hidden>Sign out</button><button type="button" class="aboutBtn" id="adminBtn">Admin</button><button type="button" class="aboutBtn" id="aboutBtn">About</button></header>\n'
        '<div class="subnav" id="subnav" role="tablist" aria-label="Tools in this simulator" hidden></div><main id="main"></main>\n' + ABOUT + GATE + '<script>\n(() => {\n"use strict";\nconst APPS = ' + apps_js + ''';
const ov = document.getElementById("about"), bar = document.querySelector(".bar i");
function about(open) { ov.hidden = !open; if (open) { bar.style.width = "0"; requestAnimationFrame(() => requestAnimationFrame(() => { bar.style.width = "100%"; })); document.getElementById("go").focus(); } }
document.getElementById("go").addEventListener("click", () => { about(false); if (window.__afterAbout) window.__afterAbout(); });
document.getElementById("aboutBtn").addEventListener("click", () => about(true));
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !ov.hidden) about(false); });
about(true);
const tabs = document.getElementById("tabs"), subnav = document.getElementById("subnav"), main = document.getElementById("main"), frames = {};
const GROUPS = [...new Set(APPS.map((a) => a.group))], lastIn = {};
function show(id) {
  if (!APPS.some((a) => a.id === id)) id = APPS[0].id;
  const cur = APPS.find((a) => a.id === id); lastIn[cur.group] = id;
  tabs.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.g === cur.group)));
  const subs = APPS.filter((a) => a.group === cur.group);
  subnav.hidden = subs.length < 2;
  subnav.replaceChildren(...subs.map((a) => { const b = document.createElement("button"); b.type = "button"; b.setAttribute("role", "tab"); b.textContent = a.name; b.title = a.sub;
    b.setAttribute("aria-selected", String(a.id === id)); b.addEventListener("click", () => show(a.id)); return b; }));
  for (const a of APPS) {
    const on = a.id === id;
    if (on && !frames[a.id]) {
      const f = document.createElement("iframe"); f.title = a.group + (a.name ? ": " + a.name : ""); f.setAttribute("allow", "clipboard-write");
      f.srcdoc = a.html; main.append(f); frames[a.id] = f;
    }
    if (frames[a.id]) frames[a.id].hidden = !on;
  }
  if (window.__onTab) window.__onTab(id);
  try { localStorage.setItem("mrd-simulator-legsci:tab", id); } catch (e) { /* ignore */ }
  if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
}
for (const g of GROUPS) {
  const b = document.createElement("button"); b.type = "button"; b.setAttribute("role", "tab"); b.dataset.g = g; b.textContent = g;
  b.addEventListener("click", () => show(lastIn[g] || APPS.find((a) => a.group === g).id)); tabs.append(b);
}
window.__wantAdmin = /admin/i.test(location.hash);
let first = location.hash.slice(1); try { first = first || localStorage.getItem("mrd-simulator-legsci:tab") || ""; } catch (e) { /* ignore */ }
show(first);
window.__lab = { show, frames };
const DAVE_BG = "''' + BG + '''", DAVE_CSS = "html,body{background:linear-gradient(rgba(12,7,7,.45),rgba(12,7,7,.55)),url(" + DAVE_BG + ") center/auto 100% no-repeat fixed,#140c0c!important}.card,section.card{background:rgba(20,12,12,.5)!important;backdrop-filter:blur(2px)}";
let theme = "dark"; try { theme = localStorage.getItem("mrd-theme") || (matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark"); } catch (e) { /* ignore */ }
function themeDoc(d) {
  if (!d || !d.documentElement) return;
  d.documentElement.dataset.theme = theme === "light" ? "light" : "dark";
  let st = d.getElementById("mrdTheme"); if (!st) { st = d.createElement("style"); st.id = "mrdTheme"; (d.head || d.documentElement).append(st); }
  st.textContent = theme === "dave" ? DAVE_CSS : "";
}
function applyTheme() {
  themeDoc(document); document.body.classList.toggle("dave", theme === "dave");
  document.getElementById("mrdTheme").textContent = theme === "dave" ? DAVE_CSS.replace("rgba(12,7,7,.45),rgba(12,7,7,.55)", "rgba(12,7,7,.35),rgba(12,7,7,.55)") : "";
  for (const f of Object.values(frames)) { try { themeDoc(f.contentDocument); } catch (e) { /* ignore */ } }
  document.querySelectorAll("[data-t]").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.t === theme)));
}
document.querySelectorAll("[data-t]").forEach((b) => b.addEventListener("click", () => { theme = b.dataset.t; try { localStorage.setItem("mrd-theme", theme); } catch (e) { /* ignore */ } applyTheme(); }));
new MutationObserver(() => { for (const f of Object.values(frames)) if (!f.dataset.th) { f.dataset.th = "1"; f.addEventListener("load", () => themeDoc(f.contentDocument)); try { themeDoc(f.contentDocument); } catch (e) { /* ignore */ } } }).observe(main, { childList: true });
for (const f of Object.values(frames)) { f.dataset.th = "1"; f.addEventListener("load", () => themeDoc(f.contentDocument)); }
applyTheme();
''' + open(os.path.join(ROOT, 'robot-lab/src/site_auth.js'), encoding='utf-8').read() + open(os.path.join(ROOT, 'robot-lab/src/access.js'), encoding='utf-8').read() + '''})();
</script>
''')
j = lambda o: json.dumps(o).replace('</', '<\\/')
inline = j([{'id': k, 'group': g, 'name': n, 'sub': s, 'html': page(b)} for k, g, n, s, b in APPS])
wr('robot-lab/robot_lab.html', '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n'
   + hub(inline).replace('</style>\n', '</style>\n</head><body>\n', 1) + '</body></html>\n')
if '--site' in sys.argv:                      # website copy: loads firebase-config.js for the sign-in page
    out = sys.argv[sys.argv.index('--site') + 1]
    open(out, 'w', encoding='utf-8').write(open(os.path.join(ROOT, 'robot-lab/robot_lab.html'), encoding='utf-8').read().replace('<script>\n(() => {', '<script src="firebase-config.js"></script>\n<script>\n(() => {', 1))
if '--artifact' in sys.argv:
    out = sys.argv[sys.argv.index('--artifact') + 1]; os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(hub(inline))
print('built', ', '.join('%s %d KB' % (k, len(page(b)) // 1024) for k, g, n, s, b in APPS), '| robot_lab.html %d KB' % (len(inline) // 1024))

#!/usr/bin/env python3
"""Copy of the UNKNOW ROBOT "Wheel 49 x 30 mm" sumo wheel as a printed hub + silicone mold, now with the SAME motor hole
and the SAME easy-release mold as all the other hubs (27x33, 34x27, 34x12, 32x12, 32x8, 42x20, 42x30):
Hub for the GM25-370 motor: 4 mm D bore 12 mm deep from the motor side (4.35 bore, 3.75 flat: small gap, slides on, the flat drives it), mold D key fills it.
Hub: 30 mm wide, tyre 10 mm thick (29 mm face = flanges 1.5 thick, 25 mm barrel, 45 deg chamfer under the top flange, tyre 10 mm over
the face), 4 mm deep 2.6 socket from the bottom that sits on the mold pin, closed top with a drill centre mark (drill the
shaft hole after casting, so no silicone gets in), 0.5 mm chamfer on the bottom edge, 6 notches in the top flange (42 mm+
hubs, high torque), printed 100 % solid.
Mold: back to ONE piece (the split one kept splitting): 3 deg draft (was 1.5) + 2 push-out holes under the hub (push with a pin/screwdriver).
Old mold: the standard one-piece cup: 2.4 base, 2.0 wall, 1.6 spill rim, 1.5 deg draft (wider at the top, so the tyre slides
out), lead-in chamfer, one centre pin. No D key, no side pin, nothing that locks the tyre in: easy to release."""
import os
import numpy as np
from manifold3d import Manifold
from wheels_all import BASE, HOLE, PIN, TUBE, RIM, cyl, mold, stl, HERE, MOLD_ARGS, HUB_ARGS
from combine import write_3mf
import wheel_32x22 as w

VIPER = os.environ.get('WHEEL') == 'viper'    # WHEEL=viper python3 wheel_49x30.py -> small Viper wheel
if VIPER:
    D, W, TYRE, MOTOR = 34, 12, 4.0, 'PULSE 850'
    SHAFT_D, SHAFT_FLAT, SHAFT_L = 3.0, 2.5, 10.0  # PULSE 850: 3 mm D-shaft, 2.5 across the flat, 10 long
    tag = 'viper_34x12'
else:
    D, W, TYRE, MOTOR = 49, 30, 10.0, 'GM25-370'
    SHAFT_D, SHAFT_FLAT, SHAFT_L = 4.0, 3.5, 12.0  # GM25-370 motor: 4 mm D-shaft, 3.5 across the flat, 12 long
    tag = '49x30'
BORE = SHAFT_D + 0.35                             # D bore with a small gap (printed holes shrink)
FLATC, DEPTH = SHAFT_FLAT + 0.25 - BORE / 2, min(SHAFT_L, W - 2.0)
FD, BD, FT = D - 2 * TYRE, D - 2 * TYRE - 4.0, 1.5
sub = 'copy_' + tag
OUT = os.path.join(HERE, sub); w.OUT = OUT
os.makedirs(OUT, exist_ok=True)


def hub():
    CH = (FD - BD) / 2
    h = cyl(0, 0.5, FD - 1.0, FD) + cyl(0.5, FT, FD) + cyl(FT - 0.01, W - FT - CH + 0.01, BD) + cyl(W - FT - CH, W - FT + 0.01, BD, FD) + cyl(W - FT, W, FD)
    if not VIPER:
        n = Manifold.cube([FD / 2, 0.22 * FD, FT + CH + 1]).translate([BD / 2 + 0.1, -0.11 * FD, W - FT - CH])
        for a in range(0, 360, 60): h -= n.rotate([0, 0, a])                       # notches, like the 42 mm hubs
    h -= w.dbore(-1, DEPTH, BORE, FLATC) + cyl(-0.01, 0.6, BORE + 1.0, BORE)          # GM25 4 mm D bore + entry chamfer (motor side)
    return h - cyl(W - 0.6, W + 0.01, 0.4, 1.6)                                       # drill centre mark on top


def mold_halves():                                  # split mold: 2 halves bolted together (2 x M3 per side), open it = tyre comes out
    k0, k1 = BASE - 0.01, BASE + DEPTH - 0.6
    key = w.dbore(k0, k1 - 0.8, BORE - 0.2, FLATC - 0.1) + (w.dbore(k1 - 0.81, k1, BORE - 0.2, FLATC - 0.1) ^ cyl(k1 - 0.81, k1, BORE - 0.2, BORE - 1.4))
    key += cyl(BASE - 0.01, BASE + 0.45, BORE + 0.6, BORE - 0.2)                      # chamfered tip, small root fillet
    top, bd = BASE + W + 0.2, D + 2 * TUBE + 2 * RIM + 6
    ro = D / 2 + (W + 0.2) * np.tan(np.radians(1.5))
    cup = mold(D, W) - cyl(BASE, BASE + 3.3, 2 * PIN + 1, 2 * PIN + 1)          # centre pin off (the D key replaces it)
    y0, y1 = D / 2 + TUBE - 0.5, bd / 2 + 8.0
    for yy in (y0, -y1):                                                               # bolt ears on the split line
        cup += Manifold.cube([8, y1 - y0, top]).translate([-4, yy, 0])
    cup -= cyl(BASE, top + 0.01, D, 2 * ro) + cyl(top - 0.8, top + 0.01, 2 * ro, 2 * ro + 1.6)
    zs = [top / 2] if top < 22 else [6.0, top - 6.0]
    for y in ((bd / 2 + 4.0), -(bd / 2 + 4.0)):
        for z in zs: cup -= Manifold.cylinder(20, 1.7, 1.7, 24).rotate([0, 90, 0]).translate([-10, y, z])
    big = 4 * D
    A = (cup ^ Manifold.cube([big, 2 * big, 3 * big]).translate([-big, -big, -big])) + key
    B = (cup ^ Manifold.cube([big, 2 * big, 3 * big]).translate([0, -big, -big])) - key
    return A, B


def mold_cup():                                     # one-piece cup like the old one (no split): 3 deg draft + 2 push-out holes under the hub
    k0, k1 = BASE - 0.01, BASE + DEPTH - 0.6
    key = w.dbore(k0, k1 - 0.8, BORE - 0.2, FLATC - 0.1) + (w.dbore(k1 - 0.81, k1, BORE - 0.2, FLATC - 0.1) ^ cyl(k1 - 0.81, k1, BORE - 0.2, BORE - 1.4))
    key += cyl(BASE - 0.01, BASE + 0.45, BORE + 0.6, BORE - 0.2)
    top, ro = BASE + W + 0.2, D / 2 + (W + 0.2) * np.tan(np.radians(3.0))
    cup = mold(D, W) - cyl(BASE, BASE + 3.3, 2 * PIN + 1, 2 * PIN + 1)
    cup -= cyl(BASE, top + 0.01, D, 2 * ro) + cyl(top - 0.8, top + 0.01, 2 * ro, 2 * ro + 1.6)   # wider draft: slides out
    cup += key
    r = (BORE / 2 + FD / 2) / 2
    for x in (r, -r): cup -= Manifold.cylinder(BASE + 2, 1.5, 1.5, 24).translate([x, 0, -1])   # push hub + tyre out from below
    return cup


def preview(H, M, path):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    rot = lambda m: m.rotate([-90, 0, 0])
    Hb = H.translate([0, 0, BASE]); sil = (cyl(BASE, BASE + W + 0.2, D) - Hb) - M
    fig, ax = plt.subplots(figsize=(7.6, 5.2), dpi=150)
    for name, m, c in (('silicone tyre (cast)', sil, '#7fd3f0'), ('mold (print)', M, '#5b6573'), ('hub (print)', Hb, '#e8b04a')):
        for i, poly in enumerate(rot(m).slice(0).to_polygons()):
            q = np.asarray(poly); ax.fill(q[:, 0], q[:, 1], color=c, lw=0.6, ec='#222222', label=name if i == 0 else None)
    ax.legend(loc='upper center', bbox_to_anchor=(0.5, 0.0), ncol=3, fontsize=8)
    ax.annotate(f'{MOTOR} {SHAFT_D:g} mm D bore\non the mold D key', (0, BASE + 2), (-D / 2 - 8, BASE + 9), fontsize=7.5, arrowprops=dict(arrowstyle='->', lw=0.7))
    ax.annotate('1.5° draft: tyre slides out', (D / 2 + 1.2, BASE + W * 0.6), (D / 2 + 4, BASE + W * 0.85), fontsize=7.5, arrowprops=dict(arrowstyle='->', lw=0.7))
    ax.set_aspect('equal'); ax.axis('off'); ax.set_title(f'{D} x {W} wheel for the {MOTOR}: hub + split mold (2 halves, M3 bolts) (section)', fontsize=9.5)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


if __name__ == '__main__':
    import glob
    for g in glob.glob(os.path.join(OUT, '*.gcode')): os.remove(g)
    H = hub(); M = mold_cup()
    Mp = M
    print('hub^mold overlap', round((H.translate([0, 0, BASE]) ^ M).volume(), 3), '| parts', len(H.decompose()), len(M.decompose()),
          '| key clearance', 0.1, '| bore', BORE, 'flat across', round(BORE / 2 + FLATC, 2), 'depth', DEPTH, '| tyre over face', (D - FD) / 2)
    stl(H, f'{sub}/hub_{tag}.stl'); stl(Mp, f'{sub}/mold_{tag}.stl')
    mb = Mp.bounding_box(); xh = mb[0] - 6 - FD / 2
    both = Manifold.compose([Mp, H.translate([xh, 0, 0])]); b = both.bounding_box()
    stl(both.translate([-(b[0] + b[3]) / 2, 0, 0]), f'{sub}/hub_and_mold_{tag}.stl')
    sx = 117.5 - (b[0] + b[3]) / 2
    write_3mf(os.path.join(OUT, f'hub_and_mold_{tag}.3mf'), [('mold', M, sx, 117.5), ('hub', H, xh + sx, 117.5)])
    print(w.slice_gcode(os.path.join(OUT, f'hub_{tag}.stl'), HUB_ARGS + ['--center', '117.5,117.5'], f'hub_{tag}'))
    print(w.slice_gcode(os.path.join(OUT, f'mold_{tag}.stl'), MOLD_ARGS + ['--center', '117.5,117.5'], f'mold_{tag}'))
    print(w.slice_gcode(os.path.join(OUT, f'hub_and_mold_{tag}.3mf'), ['--dont-arrange'], f'hub_and_mold_{tag}'))
    preview(H, M, os.path.join(OUT, f'preview_{tag}.png'))
    print(sorted(os.listdir(OUT)))

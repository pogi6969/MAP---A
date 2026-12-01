#!/usr/bin/env python3
"""Copy of the UNKNOW ROBOT "Wheel 49 x 30 mm" sumo wheel as a printed hub + silicone mold, now with the SAME motor hole
and the SAME easy-release mold as all the other hubs (27x33, 34x27, 34x12, 32x12, 32x8, 42x20, 42x30):
Hub: 30 mm wide, tyre 10 mm thick (29 mm face = flanges 1.5 thick, 25 mm barrel, 45 deg chamfer under the top flange, tyre 10 mm over
the face), 4 mm deep 2.6 socket from the bottom that sits on the mold pin, closed top with a drill centre mark (drill the
shaft hole after casting, so no silicone gets in), 0.5 mm chamfer on the bottom edge, 6 notches in the top flange (42 mm+
hubs, high torque), printed 100 % solid.
Mold: the standard one-piece cup: 2.4 base, 2.0 wall, 1.6 spill rim, 1.5 deg draft (wider at the top, so the tyre slides
out), lead-in chamfer, one centre pin. No D key, no side pin, nothing that locks the tyre in: easy to release."""
import os
import numpy as np
from manifold3d import Manifold
from wheels_all import BASE, HOLE, PIN, TUBE, RIM, cyl, mold, stl, HERE, MOLD_ARGS, HUB_ARGS
from combine import write_3mf
import wheel_32x22 as w

D, W = 49, 30
TYRE = 10.0                                  # tyre thickness over the hub face
FD, BD, FT = D - 2 * TYRE, D - 2 * TYRE - 4.0, 1.5    # 29 mm face, 25 mm barrel
OUT = os.path.join(HERE, 'copy_49x30'); w.OUT = OUT
os.makedirs(OUT, exist_ok=True)


def hub():
    CH = (FD - BD) / 2
    h = cyl(0, 0.5, FD - 1.0, FD) + cyl(0.5, FT, FD) + cyl(FT - 0.01, W - FT - CH + 0.01, BD) + cyl(W - FT - CH, W - FT + 0.01, BD, FD) + cyl(W - FT, W, FD)
    n = Manifold.cube([FD / 2, 0.22 * FD, FT + CH + 1]).translate([BD / 2 + 0.1, -0.11 * FD, W - FT - CH])
    for a in range(0, 360, 60): h -= n.rotate([0, 0, a])                           # notches, like the 42 mm hubs
    h -= cyl(-1, 4.0, HOLE) + cyl(-0.01, 0.4, HOLE + 0.8, HOLE)                       # same 2.6 socket as the other hubs
    return h - cyl(W - 0.6, W + 0.01, 0.4, 1.6)                                       # drill centre mark on top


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
    ax.annotate('2.6 socket 4 deep on the mold pin\n(drill the shaft hole after casting)', (0, BASE + 2), (-D / 2 - 8, BASE + 9), fontsize=7.5, arrowprops=dict(arrowstyle='->', lw=0.7))
    ax.annotate('1.5° draft: tyre slides out', (D / 2 + 1.2, BASE + W * 0.6), (D / 2 + 4, BASE + W * 0.85), fontsize=7.5, arrowprops=dict(arrowstyle='->', lw=0.7))
    ax.set_aspect('equal'); ax.axis('off'); ax.set_title(f'{D} x {W} wheel: standard hub socket + easy-release mold (section)', fontsize=9.5)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)


if __name__ == '__main__':
    import glob
    for g in glob.glob(os.path.join(OUT, '*.gcode')): os.remove(g)
    H, M = hub(), mold(D, W)
    print('hub^mold overlap', round((H.translate([0, 0, BASE]) ^ M).volume(), 3), '| parts', len(H.decompose()), len(M.decompose()),
          '| pin clearance', (HOLE - PIN) / 2, '| tyre over face', (D - FD) / 2)
    tag, sub = '49x30', 'copy_49x30'
    stl(H, f'{sub}/hub_{tag}.stl'); stl(M, f'{sub}/mold_{tag}.stl')
    xh = -((D + 2 * TUBE + 2 * RIM + 6) / 2 + 3 + FD / 2)
    both = Manifold.compose([M, H.translate([xh, 0, 0])]); b = both.bounding_box()
    stl(both.translate([-(b[0] + b[3]) / 2, 0, 0]), f'{sub}/hub_and_mold_{tag}.stl')
    sx = 117.5 - (b[0] + b[3]) / 2
    write_3mf(os.path.join(OUT, f'hub_and_mold_{tag}.3mf'), [('mold', M, sx, 117.5), ('hub', H, xh + sx, 117.5)])
    print(w.slice_gcode(os.path.join(OUT, f'hub_{tag}.stl'), HUB_ARGS + ['--center', '117.5,117.5'], f'hub_{tag}'))
    print(w.slice_gcode(os.path.join(OUT, f'mold_{tag}.stl'), MOLD_ARGS + ['--center', '117.5,117.5'], f'mold_{tag}'))
    print(w.slice_gcode(os.path.join(OUT, f'hub_and_mold_{tag}.3mf'), ['--dont-arrange'], f'hub_and_mold_{tag}'))
    preview(H, M, os.path.join(OUT, f'preview_{tag}.png'))
    print(sorted(os.listdir(OUT)))

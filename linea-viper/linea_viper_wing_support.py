#!/usr/bin/env python3
"""LineaViper-X16 PULSE 850 chassis + built-in snap-off supports for the rear wing (any slicer, no slicer supports needed).
The wing sits 40 mm up on 3 slim struts, all of it behind the plate, so it wobbles and its first layer bridges in the air.
Supports: two grid blocks (1.0 mm walls) between the struts, standing on the bed on one wide 0.64 mm base (can't tip over),
each with a flat top plate one layer (0.32) under the wing: the wing prints onto them and lifts off cleanly.
Small snap-off ties (1.0 x 0.64 mm contact) hold the 3 struts steady at 3 heights. After printing: snap the blocks sideways,
then trim the tie nubs on the struts with a knife."""
import os, re, subprocess
import numpy as np
from manifold3d import Manifold
import linea_viper_multi as lv
import linea_viper_pulse850 as p8

GAP_Z, GAP_XY, WALL, PITCH_G = 0.32, 0.4, 1.0, 6.5     # one layer under the wing, side gap to the struts, wall, grid pitch
TIE_Z = (21.0, 29.0, 36.0)                              # tie heights
BASE_T = 0.64


def box(x0, x1, y0, y1, z0, z1): return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])


def wing_support():
    YC, h = lv.YC, p8.STRUT_T / 2
    x0, x1, z1 = p8.XT + 0.6, p8.XL - 0.6, p8.ZB - GAP_Z
    xr = lambda z: 0.8 + (p8.XT - 0.8) / (p8.ZB - lv.T) * (z - lv.T)        # strut rear edge at height z
    xf = lambda z: 6.8 + (p8.XL - 6.8) / (p8.ZB - lv.T) * (z - lv.T)        # strut front edge at height z
    sup = box(p8.XT - 4.0, x1, YC - p8.WING_HALF - 3, YC + p8.WING_HALF + 3, 0, BASE_T)   # wide base on the bed
    for ya, yb in ((YC - 25 + h + GAP_XY, YC - h - GAP_XY), (YC + h + GAP_XY, YC + 25 - h - GAP_XY)):
        g = box(x0, x1, ya, yb, 0, z1) - box(x0 + WALL, x1 - WALL, ya + WALL, yb - WALL, -1, z1 + 1)   # frame
        for y in np.arange(ya + PITCH_G, yb - WALL, PITCH_G): g += box(x0, x1, y - WALL / 2, y + WALL / 2, 0, z1)
        xm = (x0 + x1) / 2; g += box(xm - WALL / 2, xm + WALL / 2, ya, yb, 0, z1)
        g += box(x0, x1, ya, yb, z1 - 1.0, z1)                                  # flat top plate under the wing
        sup += g
        for z in TIE_Z:                                                         # snap-off ties to the struts beside this block
            lo, hi = max(xr(z), x0 + 1), min(xf(z), x1 - 1)
            if hi - lo < 2: continue
            xc = (lo + hi) / 2
            for ys, yw in ((ya, ya - GAP_XY - 0.15), (yb, yb + GAP_XY + 0.15)):
                sup += box(xc - 0.5, xc + 0.5, min(ys, yw), max(ys, yw), z, z + 0.64)
    return sup


if __name__ == '__main__':
    yl = 2 * lv.YC - p8.YH
    lv.HOLES = [h for h in lv.HOLES if abs(h[2] - 2.7) > 0.01] + [(p8.MX - p8.S / 2, p8.YH, 3.3), (p8.MX + p8.S / 2, p8.YH, 3.3), (p8.MX - p8.S / 2, yl, 3.3), (p8.MX + p8.S / 2, yl, 3.3)]
    A, s0 = lv.VERSIONS['X16']
    ch = lv.chassis(A) + p8.board_posts() + p8.spoiler()
    sup = wing_support()
    wing_under = box(p8.XT, p8.XL, lv.YC - p8.WING_HALF, lv.YC + p8.WING_HALF, p8.ZB - GAP_Z, p8.ZB)
    print('support/chassis overlap (ties only)', round((sup ^ ch).volume(), 2), 'mm3 | gap under wing clear', round((sup ^ wing_under).volume(), 3),
          '| plate clear', round((sup ^ lv.chassis(A)).volume(), 3), '| support volume', round(sup.volume() / 1000, 2), 'cm3')
    allm = ch + sup
    bb = allm.bounding_box(); allm = allm.translate([-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]])
    name = 'LineaViper-X16_PULSE850_chassis_wing_support'
    me = allm.to_mesh(); V = np.asarray(me.vert_properties)[:, :3]; Tr = V[np.asarray(me.tri_verts)].astype('<f4')
    r = np.zeros(len(Tr), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); r['v'] = Tr
    open(os.path.join(lv.HERE, name + '.stl'), 'wb').write(b'\0' * 80 + np.uint32(len(Tr)).tobytes() + r.tobytes())
    for f in os.listdir(lv.HERE):
        if f.startswith(name) and f.endswith('.gcode'): os.remove(os.path.join(lv.HERE, f))
    gc = os.path.join(lv.HERE, name + '.gcode')
    subprocess.run(['prusa-slicer', '--export-gcode', '--load', os.path.join(lv.HERE, 'cr6se_petg_fast.ini'), '--fill-density', '15%', '--perimeters', '2',
                    '--center', '117.5,117.5', '--output', gc, os.path.join(lv.HERE, name + '.stl')], check=True, capture_output=True)
    t = re.search(r'estimated printing time \(normal mode\) = ([^\n]+)', open(gc).read()).group(1)
    out = os.path.join(lv.HERE, name + '_PETG_' + ''.join(n + u for n, u in re.findall(r'(\d+)([dhm])', t)) + '.gcode'); os.replace(gc, out)
    print(os.path.basename(out), '| bbox', np.round(allm.bounding_box(), 1))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), dpi=120, gridspec_kw={'width_ratios': [1, 1.25]})
    yc = lv.YC + 12.5
    for m, c, lab in ((ch, '#9aa3ad', 'chassis + wing'), (sup, '#f2994a', 'snap-off support')):           # side section between the struts
        for i, q in enumerate(m.rotate([90, 0, 0]).slice(yc).to_polygons()):
            q = np.asarray(q); a1.fill(q[:, 0], -q[:, 1], color=c, ec='#333', lw=0.4, label=lab if i == 0 else None)
    a1.set_xlim(-26, 14); a1.set_ylim(-1, 50); a1.set_aspect('equal'); a1.legend(fontsize=7, loc='upper right'); a1.set_title('side cut between the struts', fontsize=9)
    xs = (p8.XT + p8.XL) / 2
    for m, c in ((ch, '#9aa3ad'), (sup, '#f2994a')):                                                      # rear cut through the wing
        for q in m.rotate([0, -90, 0]).slice(xs).to_polygons():
            q = np.asarray(q); a2.fill(q[:, 1], -q[:, 0], color=c, ec='#333', lw=0.4)
    a2.set_aspect('equal'); a2.set_title('cut across the wing (from behind): 3 struts, 2 support blocks, ties', fontsize=9)
    fig.suptitle('LineaViper-X16 PULSE 850: wing with built-in snap-off supports', fontsize=10); fig.tight_layout()
    fig.savefig(os.path.join(lv.HERE, 'preview_wing_support.png'))

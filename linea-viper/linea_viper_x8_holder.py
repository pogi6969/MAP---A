#!/usr/bin/env python3
"""8-channel (Linea Viper X8) sensor holder for the latest LineaViper-X16 PULSE 850 chassis.
Bolts onto the X16 front arms exactly like the X16 crossbar (arms at +-70.5 mm, 2 x M3 per side, 6.5 mm apart), but its
board slots run in to +-15 mm, so the X8 board screws on at any hole spacing from 30 to 127 mm. 4 mm thick, 16 mm deep."""
import os, re, subprocess
import numpy as np
import linea_viper_multi as lv

from manifold3d import CrossSection, Manifold
A = lv.VERSIONS['X16'][0]          # X16 / PULSE 850 arm offset (70.5)
S0 = 6.0                           # board screw slots start this far from the centre
WIN_W, WIN_D = 96.0, 12.0          # centre window for the 8 sensors (8 x 12 mm pitch = 84 mm + margin)
DEPTH, ROW = 28.0, 10.5            # holder depth (y) and the two screw-slot rows at y = +-ROW
OUT = 'LineaViper-X16_PULSE850_X8_holder'
c = lv.rect(-A - 6, A + 6, -DEPTH / 2, DEPTH / 2) - lv.rect(-WIN_W / 2, WIN_W / 2, -WIN_D / 2, WIN_D / 2)   # window in the middle
for s in (1, -1):
    for dy in (-lv.PITCH / 2, lv.PITCH / 2): c -= lv.circ(s * A, dy, 3.4)                          # M3 to the chassis arm (same as X16)
    for y in (ROW, -ROW): c -= CrossSection.batch_hull([lv.circ(s * S0, y, 3.4), lv.circ(s * (A - 7), y, 3.4)])   # board screw slots
m = Manifold.extrude(c, lv.T)
me = m.to_mesh(); V = np.asarray(me.vert_properties)[:, :3]; T = V[np.asarray(me.tri_verts)].astype('<f4')
r = np.zeros(len(T), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); r['v'] = T
open(os.path.join(lv.HERE, OUT + '.stl'), 'wb').write(b'\0' * 80 + np.uint32(len(T)).tobytes() + r.tobytes())
print('size', np.round(np.array(m.bounding_box()[3:]) - np.array(m.bounding_box()[:3]), 1), 'parts', len(m.decompose()),
      '| window', WIN_W, 'x', WIN_D, '| board screws: rows at y +-', ROW, ', any spacing', 2 * S0, '-', 2 * (A - 7), 'mm')
gc = os.path.join(lv.HERE, OUT + '.gcode')
subprocess.run(['prusa-slicer', '--export-gcode', '--load', os.path.join(lv.HERE, 'cr6se_petg_fast.ini'), '--fill-density', '15%', '--perimeters', '2',
                '--center', '117.5,117.5', '--output', gc, os.path.join(lv.HERE, OUT + '.stl')], check=True, capture_output=True)
t = re.search(r'estimated printing time \(normal mode\) = ([^\n]+)', open(gc).read()).group(1)
name = os.path.join(lv.HERE, OUT + '_PETG_' + ''.join(n + u for n, u in re.findall(r'(\d+)([dhm])', t)) + '.gcode'); os.replace(gc, name); print(os.path.basename(name))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(9, 3.2), dpi=130)
for q in sorted(m.slice(2.0).to_polygons(), key=lambda q: -np.ptp(np.asarray(q)[:, 0])):
    q = np.asarray(q); ax.fill(q[:, 0], q[:, 1], color='#f2994a' if abs(np.ptp(q[:, 0])) > 140 else 'white', ec='#333', lw=0.7)
for x in (-A, A): ax.text(x, DEPTH / 2 + 2, 'M3 to chassis arm', ha='center', fontsize=7)
ax.annotate('', (-(A - 7), -DEPTH / 2 - 2.5), (A - 7, -DEPTH / 2 - 2.5), arrowprops=dict(arrowstyle='<->', lw=0.7)); ax.text(0, 0, f'window {WIN_W:g} x {WIN_D:g} for the 8 sensors', ha='center', va='center', fontsize=8); ax.text(0, -DEPTH / 2 - 6, f'X8 board screws: 2 slot rows, any spacing {2*S0:g}-{2*(A-7):g} mm', ha='center', fontsize=8)
ax.set_aspect('equal'); ax.axis('off'); ax.set_title('Linea Viper X8 holder for the X16 PULSE 850 chassis (top view)', fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(lv.HERE, 'preview_X8_holder.png'))

#!/usr/bin/env python3
"""8-channel (Linea Viper X8) sensor holder for the latest LineaViper-X16 PULSE 850 chassis.
Bolts onto the X16 front arms exactly like the X16 crossbar (arms at +-70.5 mm, 2 x M3 per side, 6.5 mm apart), but its
board slots run in to +-6 mm, so the X8 board screws on at any hole spacing from 12 to 127 mm. 4 mm thick, 30 mm deep;
the screw parts are only 2 mm thick: M3 nut grooves under the board slots (nut can't turn), screw-head seats at the arm holes."""
import os, re, subprocess
import numpy as np
import linea_viper_multi as lv

import linea_viper_x8_pulse850 as x8
A = lv.VERSIONS['X16'][0]          # X16 / PULSE 850 arm offset (70.5)
S0, WIN_W, WIN_D, DEPTH, ROW, THIN = x8.S0, x8.WIN_W, x8.WIN_D, x8.DEPTH, x8.ROW, x8.THIN
OUT = 'LineaViper-X16_PULSE850_X8_holder'
m = x8.x8_holder(A)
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
fig, (ax, a2) = plt.subplots(1, 2, figsize=(13, 3.8), dpi=130, gridspec_kw={'width_ratios': [3.3, 1]})
for q in sorted(m.slice(3.0).to_polygons(), key=lambda q: -np.ptp(np.asarray(q)[:, 0])):
    q = np.asarray(q); ax.fill(q[:, 0], q[:, 1], color='#f2994a' if abs(np.ptp(q[:, 0])) > 140 else 'white', ec='#333', lw=0.7)
for q in m.slice(1.0).to_polygons(): q = np.asarray(q); ax.plot(*np.vstack([q, q[:1]]).T, 'k--', lw=0.5)
for s in (1, -1):
    for dy in (-lv.PITCH / 2, lv.PITCH / 2): ax.add_patch(plt.Circle((s * A, dy), 1.7, fc='white', ec='#333', lw=0.6))
for x in (-A, A): ax.text(x, DEPTH / 2 + 2, 'M3 to arm: head seat, 2 mm', ha='center', fontsize=7)
ax.text(0, 0, f'window {WIN_W:g} x {WIN_D:g} for the 8 sensors', ha='center', va='center', fontsize=8)
ax.text(0, -DEPTH / 2 - 5, f'board screw slots (any spacing {2*S0:g}-{2*(A-7):g} mm): 2 mm thick, nut grooves underneath (dashed)', ha='center', fontsize=8)
ax.set_aspect('equal'); ax.axis('off'); ax.set_title('Linea Viper X8 holder for the X16 PULSE 850 chassis (top view)', fontsize=9)
for q in m.rotate([0, 90, 0]).slice(-30.0).to_polygons(): q = np.asarray(q); a2.fill(q[:, 1], q[:, 0], color='#f2994a', ec='#333', lw=0.7)
for y in (ROW, -ROW): a2.add_patch(plt.Rectangle((y - 2.75, THIN - 2.4), 5.5, 2.4, fc='#9aa3ad', ec='#333', lw=0.6)); a2.plot([y, y], [lv.T + 2.5, -1.5], 'k:', lw=0.8)
a2.text(ROW, lv.T + 3.2, '2 mm', ha='center', fontsize=7); a2.text(0, lv.T + 1, '4 mm', ha='center', fontsize=7); a2.text(-ROW, -2.8, 'M3 nut', ha='center', fontsize=7)
a2.set_aspect('equal'); a2.set_xlim(-17, 17); a2.set_ylim(-4, 9); a2.axis('off'); a2.set_title('cut across a slot row', fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(lv.HERE, 'preview_X8_holder.png'))

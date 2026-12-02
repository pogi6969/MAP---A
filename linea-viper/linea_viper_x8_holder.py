#!/usr/bin/env python3
"""8-channel (Linea Viper X8) sensor holder for the latest LineaViper-X16 PULSE 850 chassis.
Bolts onto the X16 front arms exactly like the X16 crossbar (arms at +-70.5 mm, 2 x M3 per side, 6.5 mm apart), but its
board slots run in to +-15 mm, so the X8 board screws on at any hole spacing from 30 to 127 mm. 4 mm thick, 16 mm deep."""
import os, re, subprocess
import numpy as np
import linea_viper_multi as lv

A = lv.VERSIONS['X16'][0]          # X16 / PULSE 850 arm offset (70.5)
S0 = lv.VERSIONS['X8'][1]          # X8 slot inner end (15)
OUT = 'LineaViper-X16_PULSE850_X8_holder'
m = lv.crossbar(A, S0)
me = m.to_mesh(); V = np.asarray(me.vert_properties)[:, :3]; T = V[np.asarray(me.tri_verts)].astype('<f4')
r = np.zeros(len(T), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); r['v'] = T
open(os.path.join(lv.HERE, OUT + '.stl'), 'wb').write(b'\0' * 80 + np.uint32(len(T)).tobytes() + r.tobytes())
print('size', np.round(np.array(m.bounding_box()[3:]) - np.array(m.bounding_box()[:3]), 1), 'parts', len(m.decompose()),
      '| board screw spacing', 2 * S0, '-', 2 * (A - 7), 'mm | arm holes at +-', A)
gc = os.path.join(lv.HERE, OUT + '.gcode')
subprocess.run(['prusa-slicer', '--export-gcode', '--load', os.path.join(lv.HERE, 'cr6se_petg_fast.ini'), '--fill-density', '15%', '--perimeters', '2',
                '--center', '117.5,117.5', '--output', gc, os.path.join(lv.HERE, OUT + '.stl')], check=True, capture_output=True)
t = re.search(r'estimated printing time \(normal mode\) = ([^\n]+)', open(gc).read()).group(1)
name = os.path.join(lv.HERE, OUT + '_PETG_' + ''.join(n + u for n, u in re.findall(r'(\d+)([dhm])', t)) + '.gcode'); os.replace(gc, name); print(os.path.basename(name))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(9, 2.6), dpi=130)
for q in sorted(m.slice(2.0).to_polygons(), key=lambda q: -np.ptp(np.asarray(q)[:, 0])):
    q = np.asarray(q); ax.fill(q[:, 0], q[:, 1], color='#f2994a' if abs(np.ptp(q[:, 0])) > 100 else 'white', ec='#333', lw=0.7)
for x in (-A, A): ax.text(x, 10, 'M3 to chassis arm', ha='center', fontsize=7)
ax.annotate('', (-(A - 7), -11), (A - 7, -11), arrowprops=dict(arrowstyle='<->', lw=0.7)); ax.text(0, -14.5, f'X8 board screws: any spacing {2*S0:g}-{2*(A-7):g} mm', ha='center', fontsize=8)
ax.set_aspect('equal'); ax.axis('off'); ax.set_title('Linea Viper X8 holder for the X16 PULSE 850 chassis (top view)', fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(lv.HERE, 'preview_X8_holder.png'))

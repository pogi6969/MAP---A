#!/usr/bin/env python3
"""One plate: 49x30 hub + mold (copy_49x30) + X8 (8ch) holder for the X16 PULSE850 chassis (linea-viper), separate objects with their own settings.
Outputs combined/hub_mold_x8holder_49x30.stl / .3mf / _PETG_<time>.gcode."""
import os, re, subprocess
import numpy as np
from manifold3d import Manifold, Mesh
import combine
HERE = os.path.dirname(os.path.abspath(__file__))
combine.SET['x8holder'] = {'layer_height': '0.32', 'fill_density': '15%', 'perimeters': '2'}


def load(f):
    b = open(f, 'rb').read(); n = int(np.frombuffer(b[80:84], '<u4')[0])
    T = np.frombuffer(b[84:84 + 50 * n], dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])['v']
    V, i = np.unique(T.reshape(-1, 3).round(4), axis=0, return_inverse=True)
    m = Manifold(Mesh(V.astype(np.float32), i.reshape(-1, 3).astype(np.uint32))); bb = m.bounding_box()
    return m.translate([-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]])


H = load(os.path.join(HERE, 'copy_49x30/hub_49x30.stl')); M = load(os.path.join(HERE, 'copy_49x30/mold_49x30.stl'))
C = load(os.path.join(HERE, '../linea-viper/LineaViper-X16_PULSE850_X8_holder.stl'))
w = lambda m: m.bounding_box()[3] - m.bounding_box()[0]
xm = 6 + w(M) / 2; xh = xm + w(M) / 2 + 6 + w(H) / 2; xc = 117.5
parts = [('mold', M, xm, 135), ('hub', H, xh, 135), ('x8holder', C, xc, 135 - w(M) / 2 - 24)]
allm = Manifold.compose([m.translate([x, y, 0]) for _, m, x, y in parts]); ab = allm.bounding_box()
assert ab[0] >= 0 and ab[1] >= 0 and ab[3] <= 235 and ab[4] <= 235, ab
assert sum((parts[i][1].translate([parts[i][2], parts[i][3], 0]) ^ parts[j][1].translate([parts[j][2], parts[j][3], 0])).volume() > 0 for i in range(3) for j in range(i)) == 0
out = os.path.join(HERE, 'combined'); name = 'hub_mold_x8holder_49x30'
me = allm.to_mesh(); V = np.asarray(me.vert_properties)[:, :3]; T = V[np.asarray(me.tri_verts)].astype('<f4')
r = np.zeros(len(T), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); r['v'] = T
open(os.path.join(out, name + '.stl'), 'wb').write(b'\0' * 80 + np.uint32(len(T)).tobytes() + r.tobytes())
combine.write_3mf(os.path.join(out, name + '.3mf'), parts)
for f in os.listdir(out):
    if f.startswith(name) and f.endswith('.gcode'): os.remove(os.path.join(out, f))
gc = os.path.join(out, name + '.gcode')
subprocess.run(['prusa-slicer', '--export-gcode', '--load', os.path.join(HERE, 'cr6se_petg_fast.ini'), '--dont-arrange', '--output', gc, os.path.join(out, name + '.3mf')], check=True, capture_output=True)
t = re.search(r'estimated printing time \(normal mode\) = ([^\n]+)', open(gc).read()).group(1)
fn = os.path.join(out, name + '_PETG_' + ''.join(n + u for n, u in re.findall(r'(\d+)([dhm])', t)) + '.gcode'); os.replace(gc, fn)
print('bed bbox', np.round(ab, 1), os.path.basename(fn))

#!/usr/bin/env python3
"""One plate: 49x30 hub + mold (copy_49x30) + Viper 34x12 hub + mold (all wheels on one plate), separate objects with their own settings.
Outputs combined/all_hubs_molds_49x30_viper34x12.stl / .3mf / _PETG_<time>.gcode."""
import os, re, subprocess
import numpy as np
from manifold3d import Manifold, Mesh
import combine
HERE = os.path.dirname(os.path.abspath(__file__))


def load(f):
    b = open(f, 'rb').read(); n = int(np.frombuffer(b[80:84], '<u4')[0])
    T = np.frombuffer(b[84:84 + 50 * n], dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])['v']
    V, i = np.unique(T.reshape(-1, 3).round(4), axis=0, return_inverse=True)
    m = Manifold(Mesh(V.astype(np.float32), i.reshape(-1, 3).astype(np.uint32))); bb = m.bounding_box()
    return m.translate([-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]])


H = load(os.path.join(HERE, 'copy_49x30/hub_49x30.stl')); M = load(os.path.join(HERE, 'copy_49x30/mold_49x30.stl'))
Hv = load(os.path.join(HERE, 'copy_viper_34x12/hub_viper_34x12.stl')); Mv = load(os.path.join(HERE, 'copy_viper_34x12/mold_viper_34x12.stl'))
w = lambda m: m.bounding_box()[3] - m.bounding_box()[0]
h = lambda m: m.bounding_box()[4] - m.bounding_box()[1]
y1 = 6 + h(M) / 2; y2 = y1 + h(M) / 2 + 8 + h(Mv) / 2
parts = [('mold', M, 6 + w(M) / 2, y1), ('hub', H, 6 + w(M) + 8 + w(H) / 2, y1),
         ('mold', Mv, 6 + w(Mv) / 2, y2), ('hub', Hv, 6 + w(Mv) + 8 + w(Hv) / 2, y2)]
allm = Manifold.compose([m.translate([x, y, 0]) for _, m, x, y in parts]); ab = allm.bounding_box()
assert ab[0] >= 0 and ab[1] >= 0 and ab[3] <= 235 and ab[4] <= 235, ab
assert sum((parts[i][1].translate([parts[i][2], parts[i][3], 0]) ^ parts[j][1].translate([parts[j][2], parts[j][3], 0])).volume() > 0 for i in range(len(parts)) for j in range(i)) == 0
out = os.path.join(HERE, 'combined'); name = 'all_hubs_molds_49x30_viper34x12'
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

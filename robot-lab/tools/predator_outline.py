"""Top-view outlines of the Predator BASE / TOP / COVER STLs for the sumo simulator (mm, centred on the wheel axle midpoint guess)."""
import json, struct, sys, numpy as np
from manifold3d import Manifold, Mesh
def load(p):
    d = open(p, 'rb').read()
    n = struct.unpack('<I', d[80:84])[0]
    if 84 + n * 50 == len(d):
        a = np.frombuffer(d[84:84 + n * 50], dtype=np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))
        tri = a['v'].reshape(-1, 3)
    else:
        tri = np.array([[float(x) for x in l.split()[1:4]] for l in d.decode().splitlines() if l.strip().startswith('vertex')], dtype=np.float32)
    v, idx = np.unique(tri.round(4), axis=0, return_inverse=True)
    return v.astype(np.float32), idx.reshape(-1, 3).astype(np.uint32)
out = {}
for name in ('BASE', 'TOP', 'COVER'):
    v, f = load('predator-stl/%s_PREDATOR.stl' % name)
    m = Manifold(Mesh(vert_properties=v, tri_verts=f))
    cs = m.project().simplify(0.4)
    polys = [np.asarray(p).round(1).tolist() for p in cs.to_polygons()]
    lo, hi = v.min(0), v.max(0)
    out[name] = {'polys': polys, 'min': lo.round(1).tolist(), 'max': hi.round(1).tolist(), 'status': str(m.status())}
    print(name, 'size %.1f x %.1f x %.1f mm' % tuple(hi - lo), 'polys', len(polys), 'pts', sum(len(p) for p in polys), m.status())
json.dump(out, open(sys.argv[1], 'w'))

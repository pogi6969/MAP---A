"""Fuse the 6 loose shells, flatten the bottom at z=0, add light built-in line supports (single lines, 0.25 mm gap, only flat undersides > 70 deg, 30 mm pitch, 2.5 mm first-layer feet on the bed) for the Bambu A1."""
import sys, numpy as np, trimesh
from manifold3d import Manifold, Mesh
src, out_fixed, out_sup = sys.argv[1:4]
m = trimesh.load(src)
M = Manifold(Mesh(vert_properties=np.asarray(m.vertices, dtype=np.float32), tri_verts=np.asarray(m.faces, dtype=np.uint32)))
P = sorted(M.decompose(), key=lambda p: -p.volume()); U = P[0]
for p in P[1:]:
    U = U + p
    for d in ((0, 0.3, 0), (0, -0.3, 0), (0, 0, -0.3), (0, 0, 0.3), (0.3, 0, 0), (-0.3, 0, 0)):
        if (p.translate(list(d)) ^ P[0]).volume() > 0.01: U = U + p.translate([v * 4 / 3 for v in d])   # close the 0.2 mm gap: grow 0.4 mm into the body -> fused
U = U ^ Manifold.cube([1000, 1000, 1000]).translate([-500, -500, 0])                    # flat bottom at z = 0
print('parts after fix', len(U.decompose()), 'vol', round(U.volume(), 1))

def tm(x):
    me = x.to_mesh(); return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=False)
F = tm(U); F.export(out_fixed)
GAP, W, SY, SX, STEP = 0.25, 0.5, 30.0, 45.0, 0.5                                      # z gap, single-line width, line pitch y, cross pitch x, sample step
FOOT_W, FOOT_H = 2.5, 0.2                                                                # wide foot on the bed so every support line sticks
lo, hi = F.bounds
TR = F.triangles; NZ = F.face_normals[:, 2]
def hits(px, py):                                                                         # vertical ray: z of hits and normal z
    sel = (TR[:, :, 0].min(1) <= px) & (TR[:, :, 0].max(1) >= px) & (TR[:, :, 1].min(1) <= py) & (TR[:, :, 1].max(1) >= py)
    t = TR[sel]; n = NZ[sel]
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    ok = np.abs(den) > 1e-12; a, b, c, den, n = a[ok], b[ok], c[ok], den[ok], n[ok]
    l1 = ((b[:, 1] - c[:, 1]) * (px - c[:, 0]) + (c[:, 0] - b[:, 0]) * (py - c[:, 1])) / den
    l2 = ((c[:, 1] - a[:, 1]) * (px - c[:, 0]) + (a[:, 0] - c[:, 0]) * (py - c[:, 1])) / den
    l3 = 1 - l1 - l2; ins = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
    return (l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2])[ins], n[ins]
def columns(pts):                                                                         # -> list of (x, y, z0, z1) to support
    res = []
    for k in range(len(pts)):
        z, nz = hits(pts[k][0] + 1e-4, pts[k][1] + 1.3e-4)
        if not len(z): continue
        order = np.argsort(z); z, nz = z[order], nz[order]
        keep = np.r_[True, np.diff(z) > 1e-3]; z, nz = z[keep], nz[keep]
        floor = 0.0
        for zz, n in zip(z, nz):
            if n < 0:                                                                     # entering the model from below
                if n < -0.94 and zz - floor > 2 * GAP + 0.4 and zz > 0.3:
                    res.append((pts[k][0], pts[k][1], floor + (GAP if floor > 0 else 0), zz - GAP))
            else:
                floor = zz
    return res
boxes = []
for y in np.arange(lo[1] + 1, hi[1], SY):                                                 # main lines along x
    xs = np.arange(lo[0], hi[0], STEP); c = columns(np.c_[xs, np.full_like(xs, y)])
    boxes += [Manifold.cube([STEP + 0.05, W, z1 - z0]).translate([x - STEP / 2, y - W / 2, z0]) for x, _, z0, z1 in c]
    boxes += [Manifold.cube([STEP + 0.05, FOOT_W, FOOT_H]).translate([x - STEP / 2, y - FOOT_W / 2, 0]) for x, _, z0, z1 in c if z0 == 0]
for x in np.arange(lo[0] + 2, hi[0], SX):                                                 # cross lines along y (stiffness)
    ys = np.arange(lo[1], hi[1], STEP); c = columns(np.c_[np.full_like(ys, x), ys])
    boxes += [Manifold.cube([W, STEP + 0.05, z1 - z0]).translate([x - W / 2, y - STEP / 2, z0]) for _, y, z0, z1 in c]
    boxes += [Manifold.cube([FOOT_W, STEP + 0.05, FOOT_H]).translate([x - FOOT_W / 2, y - STEP / 2, 0]) for _, y, z0, z1 in c if z0 == 0]
S = Manifold.batch_boolean(boxes, __import__('manifold3d').OpType.Add) if boxes else Manifold()
K = U
for d in ((0.6, 0, 0), (-0.6, 0, 0), (0, 0.6, 0), (0, -0.6, 0), (0, 0, GAP), (0, 0, -GAP)): K = K + U.translate(list(d))
S = S - K                                                                                 # 0.6 mm off the walls, 0.25 mm z gap: snaps off
S = Manifold.batch_boolean([p for p in S.decompose() if p.volume() > 15 or p.bounding_box()[2] < 0.01], __import__('manifold3d').OpType.Add)   # drop tiny bits
print('support boxes', len(boxes), 'support vol', round(S.volume(), 1), 'clash with part', round((S ^ U).volume(), 3))
both = trimesh.util.concatenate([F, tm(S)]); both.export(out_sup)

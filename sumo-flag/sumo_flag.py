#!/usr/bin/env python3
"""Flag attachment for a 1 kg sumo robot: 2 parts, both print flat with no supports.
1. Mount: 34 x 14 x 3 base, 2 x M3 holes 22 mm apart (or double-sided tape), square socket 5.4 mm with an M3 self-tap set screw.
2. Flag: 5 x 5 mm square pole 110 mm long plus a 60 x 45 x 1.2 mm flag plate, one piece printed lying flat.
   Push the pole into the socket (it can't spin) and lock it with the M3 set screw."""
import os, re, glob, subprocess
import numpy as np
from manifold3d import Manifold, set_circular_segments
set_circular_segments(48)
HERE = os.path.dirname(os.path.abspath(__file__))
P, PL, FW, FH, FT = 5.0, 110.0, 60.0, 45.0, 1.2       # pole side, pole length, flag width, flag height, flag thickness
SOCK, SD = P + 0.4, 20.0                              # socket hole, socket depth


def box(x0, x1, y0, y1, z0, z1): return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cyl(x, y, z0, z1, d): return Manifold.cylinder(z1 - z0, d / 2).translate([x, y, z0])


def mount():
    m = box(-17, 17, -7, 7, 0, 3)                                                        # base
    m += box(-5.7, 5.7, -5.7, 5.7, 0, 1.5 + SD)                                          # socket block
    for s in (1, -1): m += Manifold.hull(Manifold.compose([box(s * 5.7 - 0.01, s * 5.7, -2, 2, 0, 14), box(s * 11 - 0.01, s * 11, -2, 2, 0, 3)]))  # gussets
    m -= box(-SOCK / 2, SOCK / 2, -SOCK / 2, SOCK / 2, 1.5, 30)                          # square socket, 1.5 mm floor
    m -= Manifold.cylinder(8, 1.3).rotate([90, 0, 0]).translate([0, 0, 1.5 + SD - 6])    # M3 self-tap set screw from the side
    for x in (11, -11): m -= cyl(x, 0, -1, 10, 3.4) + cyl(x, 0, 3 - 0.01, 10, 7)        # M3 holes (head above the base)
    return m


def flag():                                                                              # printed lying flat: pole along x
    m = box(0, PL, 0, P, 0, P)                                                           # pole
    m += box(PL - FH, PL, P - 0.5, P + FW, 0, FT)                                        # flag plate
    m += Manifold.hull(Manifold.compose([box(PL - FH - 8, PL - FH, P - 0.01, P, 0, FT), box(PL - FH - 0.01, PL - FH, P, P + 8, 0, FT)]))  # fillet
    m -= box(-1, 1.0, -1, P + 1, P - 0.6, P + 1)                                         # chamfer-ish lead-in on the plug end
    return m


def save(m, name):
    me = m.to_mesh(); V = np.asarray(me.vert_properties)[:, :3]; T = V[np.asarray(me.tri_verts)].astype('<f4')
    r = np.zeros(len(T), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); r['v'] = T
    p = os.path.join(HERE, name); open(p, 'wb').write(b'\0' * 80 + np.uint32(len(T)).tobytes() + r.tobytes()); return p


if __name__ == '__main__':
    M, F = mount(), flag()
    for g in glob.glob(os.path.join(HERE, '*.gcode')): os.remove(g)
    plate = M.translate([60, -30, 0]) + F.translate([0, 0, 0]).translate([-PL / 2, -10, 0])
    a, b, c = save(M, 'sumo_flag_mount.stl'), save(F, 'sumo_flag_pole_and_flag.stl'), save(plate, 'sumo_flag_plate.stl')
    gc = os.path.join(HERE, 'sumo_flag.gcode')
    subprocess.run(['prusa-slicer', '--export-gcode', '--load', os.path.join(HERE, '..', 'sumo-pulse850', 'cr6se_petg_fast.ini'), '--layer-height', '0.2',
                    '--perimeters', '3', '--fill-density', '40%', '--fill-pattern', 'grid', '--top-solid-layers', '4', '--bottom-solid-layers', '4',
                    '--center', '117.5,117.5', '--output', gc, c], check=True, capture_output=True)
    t = re.search(r'estimated printing time \(normal mode\) = ([^\n]+)', open(gc).read()).group(1)
    out = os.path.join(HERE, 'sumo_flag_PETG_' + ''.join(n + u for n, u in re.findall(r'(\d+)([dhm])', t)) + '.gcode'); os.replace(gc, out)
    print(os.path.basename(out), re.search(r'filament used \[g\] = ([\d.]+)', open(out).read()[-300000:]).group(1), 'g', '| parts', len(plate.decompose()))
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    L = np.array([0.4, -0.5, 0.8]) / np.linalg.norm([0.4, -0.5, 0.8]); G = (0.72, 0.74, 0.77)
    up = F.rotate([0, -90, 0]).translate([-P / 2, -P / 2, 1.5])                          # flag standing in the mount
    fig = plt.figure(figsize=(13, 6.5))
    for k, (mm, view, title, lim) in enumerate(((plate, (40, -60), 'Print plate (both parts flat, no supports)', 75),
                                                (M + up, (18, -35), 'Assembled: pole in socket, M3 set screw', 70))):
        ax = fig.add_subplot(1, 2, k + 1, projection='3d')
        me = mm.to_mesh(); V = np.asarray(me.vert_properties)[:, :3]; T = V[np.asarray(me.tri_verts)]
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        ax.add_collection3d(Poly3DCollection(T, facecolors=np.clip(np.outer(0.4 + 0.6 * np.abs(n @ L), G), 0, 1), edgecolors='none'))
        cz = 0 if k == 0 else 60
        ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim); ax.set_zlim(cz - lim, cz + lim); ax.set_box_aspect((1, 1, 1), zoom=1.3); ax.view_init(*view); ax.axis('off')
        ax.set_title(title, fontsize=10)
    fig.suptitle('Sumo 1 kg flag attachment: mount 34 x 14 (M3 x2, 22 apart) + 5 mm pole 110 mm + 60 x 45 flag', fontsize=11)
    plt.tight_layout(); plt.savefig(os.path.join(HERE, 'preview.png'), dpi=100)

"""GM25-370 (CHR-GM25-BK370) cup wheel hub, sized from your measured hub. No coupler: the D shaft goes
straight in (loose fit) and an M3 set screw + nut holds it.
python3 make_hub.py -> gm25_hub.stl   (print bottom flange down, no supports)"""
import numpy as np, trimesh, manifold3d as m3

# ---------------- measured hub (mm) ----------------
L = 36.0                         # hub length
BODY_D = 29.3                    # body (tyre seat)
TOP_FL_D, TOP_FL_T = 30.5, 2.0   # flange at the motor side
BOT_FL_D, BOT_FL_T = 32.0, 2.0   # flange at the shaft end

# ---------------- motor ----------------
GB_D = 25.0                      # gearbox diameter
SHAFT_D, SHAFT_FLAT = 4.0, 3.5   # D shaft: diameter / across the flat
BOSS_D, BOSS_H = 7.0, 2.5        # bearing boss on the gearbox face

# ---------------- wiggle room ----------------
SHAFT_CLR = 0.4                  # added to the shaft diameter and the flat -> 4.4 / 3.9 hole
GB_CLR = 0.5                     # per side around the gearbox

# ---------------- shaft block / set screw ----------------
BLOCK = 17.0                     # solid around the shaft; the gearbox face sits on it (gearbox sticks out ~2 mm like yours)
SET_Z = 11.0                     # M3 set screw height (middle of the shaft)
ACCESS_D = 6.0                   # wide mouth of the set screw hole (screwdriver / key)
NUT_AF, NUT_T = 5.5, 2.4         # M3 nut trap (opens at the bottom face)
SEG = 160


def mf(mesh):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32), tri_verts=np.asarray(mesh.faces, np.uint32)))


def cyl(d, h, z0=0.0, n=SEG):
    return m3.Manifold.cylinder(h, d / 2, d / 2, n).translate([0, 0, z0])


def radial(d, z, length):
    return m3.Manifold.cylinder(length, d / 2, d / 2, 48).rotate([0, 90, 0]).translate([0, 0, z])


rb, rt, r = BOT_FL_D / 2, TOP_FL_D / 2, BODY_D / 2
prof = [(0, 0), (rb - 0.5, 0), (rb, 0.5), (rb, BOT_FL_T), (r, BOT_FL_T + (rb - r)),
        (r, L - TOP_FL_T - (rt - r)), (rt, L - TOP_FL_T), (rt, L - 0.5), (rt - 0.5, L), (0, L)]
hub = mf(trimesh.creation.revolve(np.array(prof), sections=SEG))

hub -= cyl(GB_D + 2 * GB_CLR, L, BLOCK)                                   # cup over the gearbox
hub -= cyl(BOSS_D + 1.5, BOSS_H + 0.5, BLOCK - BOSS_H - 0.5)              # boss recess
d, flat = SHAFT_D + SHAFT_CLR, SHAFT_FLAT + SHAFT_CLR
hub -= cyl(d, L + 2, -1, 64) - m3.Manifold.cube([d, d, L + 4]).translate([flat - d / 2, -d / 2, -2])   # loose D bore, through
hub -= radial(3.2, SET_Z, r + 2)                                          # M3 set screw onto the flat
hub -= radial(ACCESS_D, SET_Z, 3.0).translate([r - 2.0, 0, 0])            # wide mouth
w = NUT_AF + 0.4
nx = (flat - d / 2 + r) / 2 - 2.5                                         # nut trap between shaft and outside
hub -= m3.Manifold.cube([NUT_T + 0.3, w, SET_Z + w / 2 + 1]).translate([nx, -w / 2, -1])

o = hub.to_mesh()
mesh = trimesh.Trimesh(o.vert_properties[:, :3], o.tri_verts)
mesh.export(__file__.replace("make_hub.py", "gm25_hub.stl"))
print("gm25_hub.stl watertight", mesh.is_watertight, "volume %.1f cm3" % (mesh.volume / 1000))

"""GM25-370 (CHR-GM25-BK370) cup wheel hub, sized from your measured hub. No coupler, no screw: the D shaft goes
straight in with a little wiggle room for double sided tape.
python3 make_hub.py -> gm25_hub.stl   (2 hubs in one file, print bottom flange down, no supports)"""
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
SHAFT_CLR = 0.3                  # added to the shaft diameter and the flat -> 4.3 / 3.8 hole (room for thin tape)
GB_CLR = 0.5                     # per side around the gearbox

# ---------------- shaft block ----------------
BLOCK = 17.0                     # solid around the shaft; the gearbox face sits on it (gearbox sticks out ~2 mm like yours)
SEG = 160
COPIES, GAP = 2, 6.0             # hubs in the file, gap between them


def mf(mesh):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32), tri_verts=np.asarray(mesh.faces, np.uint32)))


def cyl(d, h, z0=0.0, n=SEG):
    return m3.Manifold.cylinder(h, d / 2, d / 2, n).translate([0, 0, z0])


rb, rt, r = BOT_FL_D / 2, TOP_FL_D / 2, BODY_D / 2
prof = [(0, 0), (rb - 0.5, 0), (rb, 0.5), (rb, BOT_FL_T), (r, BOT_FL_T + (rb - r)),
        (r, L - TOP_FL_T - (rt - r)), (rt, L - TOP_FL_T), (rt, L - 0.5), (rt - 0.5, L), (0, L)]
hub = mf(trimesh.creation.revolve(np.array(prof), sections=SEG))

hub -= cyl(GB_D + 2 * GB_CLR, L, BLOCK)                                   # cup over the gearbox
hub -= cyl(BOSS_D + 1.5, BOSS_H + 0.5, BLOCK - BOSS_H - 0.5)              # boss recess
d, flat = SHAFT_D + SHAFT_CLR, SHAFT_FLAT + SHAFT_CLR
hub -= cyl(d, L + 2, -1, 64) - m3.Manifold.cube([d, d, L + 4]).translate([flat - d / 2, -d / 2, -2])   # loose D bore, through
step = BOT_FL_D + GAP                                                     # 2 in 1 file, side by side
one = hub
for k in range(1, COPIES):
    hub = hub + one.translate([k * step, 0, 0])
hub = hub.translate([-(COPIES - 1) * step / 2, 0, 0])

o = hub.to_mesh()
mesh = trimesh.Trimesh(o.vert_properties[:, :3], o.tri_verts)
mesh.export(__file__.replace("make_hub.py", "gm25_hub.stl"))
print("gm25_hub.stl: %d hubs, watertight" % COPIES, mesh.is_watertight, "volume %.1f cm3" % (mesh.volume / 1000))

"""GM25-370 (CHR-GM25-BK370) cup wheel hub: slides over the 25 mm gearbox, set screw onto the 4 mm D shaft.
python3 make_hub.py  ->  gm25_hub.stl   (print bottom flange down, no supports)"""
import numpy as np, trimesh, manifold3d as m3

# ---------------- sizes (mm) ----------------
GB_D, GB_LEN = 25.0, 21.0      # gearbox diameter / length (measure yours: length changes with ratio)
SHAFT_D, SHAFT_FLAT = 4.0, 3.5 # D shaft: diameter / across the flat
SHAFT_LEN = 10.0               # shaft out of the gearbox face
BOSS_D, BOSS_H = 7.0, 2.5      # bearing boss on the gearbox face
CLR = 0.3                      # print clearance
BODY_D = 28.0                  # hub body (tyre seat)
TOP_FL_D, TOP_FL_T = 32.0, 2.5 # flange at the motor side
BOT_FL_D, BOT_FL_T = 31.0, 2.0 # flange at the shaft end
BASE = 1.0                     # solid below the shaft end
SCREW_D, SCREW_Z = 3.2, None   # M3 set screw hole (None = middle of the shaft)
NUT_AF, NUT_T = 5.5, 2.4       # M3 nut trap (opens at the bottom face)
SEG = 160

face_z = BASE + SHAFT_LEN + 0.5          # gearbox face height inside the hub
L = face_z + GB_LEN + 0.5                # total hub length
SCREW_Z = SCREW_Z or BASE + SHAFT_LEN / 2


def mf(mesh):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32), tri_verts=np.asarray(mesh.faces, np.uint32)))


def cyl(d, h, z0=0.0, n=SEG):
    return m3.Manifold.cylinder(h, d / 2, d / 2, n).translate([0, 0, z0])


rb, rt, r = BOT_FL_D / 2, TOP_FL_D / 2, BODY_D / 2
prof = [(0, 0), (rb - 0.5, 0), (rb, 0.5), (rb, BOT_FL_T), (r, BOT_FL_T + (rb - r)),
        (r, L - TOP_FL_T - (rt - r)), (rt, L - TOP_FL_T), (rt, L - 0.8), (rt - 0.8, L), (0, L)]
hub = mf(trimesh.creation.revolve(np.array(prof), sections=SEG))

hub -= cyl(GB_D + 2 * CLR, L, face_z)                                  # cup over the gearbox
hub -= cyl(BOSS_D + 2 * CLR + 0.6, BOSS_H + 0.6, face_z - BOSS_H - 0.6)  # boss recess
d = SHAFT_D + CLR / 2
shaft = cyl(d, L + 2, -1, 64) - m3.Manifold.cube([d, d, L + 4]).translate([SHAFT_FLAT + CLR / 2 - d / 2, -d / 2, -2])
hub -= shaft                                                            # D bore, through
hub -= m3.Manifold.cylinder(r + 2, SCREW_D / 2, SCREW_D / 2, 32).rotate([0, 90, 0]).translate([0, 0, SCREW_Z])
nx = (d / 2 + r) / 2 - 1.5                                              # nut trap between shaft and outside
w = NUT_AF + 0.4
hub -= m3.Manifold.cube([NUT_T + 0.3, w, SCREW_Z + w / 2 + 1]).translate([nx, -w / 2, -1])

out = hub.to_mesh()
mesh = trimesh.Trimesh(out.vert_properties[:, :3], out.tri_verts)
mesh.export(__file__.replace("make_hub.py", "gm25_hub.stl"))
print("hub length %.1f mm, body %.1f, flanges %.1f / %.1f, watertight %s, volume %.1f cm3"
      % (L, BODY_D, TOP_FL_D, BOT_FL_D, mesh.is_watertight, mesh.volume / 1000))

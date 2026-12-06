"""GM25-370 (CHR-GM25-BK370) cup wheel hub, sized from your measured hub.
python3 make_hub.py ->
  gm25_hub.stl         like yours: brass 3-hole flange coupler in the bottom, side hole to reach its grub screw
  gm25_hub_direct.stl  no coupler: the D shaft goes straight into the hub, held by an M3 set screw
Print bottom flange down, no supports. All shaft / gearbox fits are loose (wiggle room)."""
import numpy as np, trimesh, manifold3d as m3

# ---------------- measured hub (mm) ----------------
L = 36.0                         # hub length
BODY_D = 29.3                    # body (tyre seat)
TOP_FL_D, TOP_FL_T = 30.5, 2.0   # flange at the motor side
BOT_FL_D, BOT_FL_T = 32.0, 2.0   # flange at the shaft end
ACCESS_D, ACCESS_Z = 6.0, 13.0   # side hole (to the coupler grub screw), centre height from the bottom

# ---------------- motor ----------------
GB_D = 25.0                      # gearbox diameter
SHAFT_D, SHAFT_FLAT = 4.0, 3.5   # D shaft
BOSS_D = 7.0                     # bearing boss on the gearbox face

# ---------------- brass flange coupler (gm25_hub.stl) ----------------
FLANGE_D, FLANGE_T = 18.0, 2.5   # coupler flange
FLANGE_PCD, FLANGE_HOLES = 12.0, 3   # screw holes: circle, count (120 deg apart)
COLLAR_D = 8.0                   # coupler collar (must stay under PCD - 3.5)
PLATE = 7.0                      # bottom plate (M3 x 8 screws into it)
SCREW_PILOT = 2.5                # M3 self-tapping pilot

# ---------------- wiggle room ----------------
GB_CLR = 0.5                     # per side around the gearbox
SHAFT_CLR = 0.4                  # on the shaft diameter and the flat (direct hub)
COUPLER_CLR = 0.3                # per side around the coupler flange and collar

# ---------------- direct hub ----------------
BLOCK = 13.0                     # solid around the shaft
SET_Z = 7.0                      # M3 set screw height
NUT_AF, NUT_T = 5.5, 2.4         # M3 nut trap (opens at the bottom face)
SEG = 160


def mf(mesh):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32), tri_verts=np.asarray(mesh.faces, np.uint32)))


def cyl(d, h, z0=0.0, n=SEG):
    return m3.Manifold.cylinder(h, d / 2, d / 2, n).translate([0, 0, z0])


def radial(d, z, length):
    return m3.Manifold.cylinder(length, d / 2, d / 2, 48).rotate([0, 90, 0]).translate([0, 0, z])


def outer():
    rb, rt, r = BOT_FL_D / 2, TOP_FL_D / 2, BODY_D / 2
    prof = [(0, 0), (rb - 0.5, 0), (rb, 0.5), (rb, BOT_FL_T), (r, BOT_FL_T + (rb - r)),
            (r, L - TOP_FL_T - (rt - r)), (rt, L - TOP_FL_T), (rt, L - 0.5), (rt - 0.5, L), (0, L)]
    return mf(trimesh.creation.revolve(np.array(prof), sections=SEG))


def coupler_hub():
    h = outer()
    h -= cyl(GB_D + 2 * GB_CLR, L, PLATE)                                    # cup over the gearbox (and shaft)
    h -= cyl(FLANGE_D + 2 * COUPLER_CLR, FLANGE_T + 0.3, -0.01)              # coupler flange pocket
    h -= cyl(COLLAR_D + 2 * COUPLER_CLR, PLATE + 1, -0.5)              # collar / shaft hole
    for k in range(FLANGE_HOLES):
        a = np.radians(90 + k * 360 / FLANGE_HOLES)
        h -= cyl(SCREW_PILOT, PLATE + 1, -0.5, 24).translate([FLANGE_PCD / 2 * np.cos(a), FLANGE_PCD / 2 * np.sin(a), 0])
    h -= radial(ACCESS_D, ACCESS_Z, BODY_D)                                  # grub screw access hole
    return h


def direct_hub():
    h = outer()
    h -= cyl(GB_D + 2 * GB_CLR, L, BLOCK)                                    # cup over the gearbox
    h -= cyl(BOSS_D + 1.5, 3, BLOCK - 3)                                     # boss recess
    d, flat = SHAFT_D + SHAFT_CLR, SHAFT_FLAT + SHAFT_CLR
    shaft = cyl(d, L + 2, -1, 64) - m3.Manifold.cube([d, d, L + 4]).translate([flat - d / 2, -d / 2, -2])
    h -= shaft                                                               # loose D bore, through
    h -= radial(3.2, SET_Z, BODY_D)                                          # M3 set screw
    h -= radial(ACCESS_D, SET_Z, BODY_D).translate([BODY_D / 2 - 2.0, 0, 0]) # wide mouth like yours
    w = NUT_AF + 0.4
    nx = (d / 2 + BODY_D / 2) / 2 - 2.0
    h -= m3.Manifold.cube([NUT_T + 0.3, w, SET_Z + w / 2 + 1]).translate([nx, -w / 2, -1])
    return h


for name, part in (("gm25_hub.stl", coupler_hub()), ("gm25_hub_direct.stl", direct_hub())):
    o = part.to_mesh()
    mesh = trimesh.Trimesh(o.vert_properties[:, :3], o.tri_verts)
    mesh.export(__file__.replace("make_hub.py", name))
    print(name, "watertight", mesh.is_watertight, "volume %.1f cm3" % (mesh.volume / 1000))

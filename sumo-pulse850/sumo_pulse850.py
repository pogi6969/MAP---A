#!/usr/bin/env python3
"""Small sumo chassis in the style of the grey reference (box, low wedge blade, 2 front sensor windows, top screw holes,
5 mm rear bar), ONE PIECE with the motor holder, for 2 x PULSE 850 (can 15.5 round / 12 across the flats x 26.7,
gearbox 13 x 12 x 11, 3 mm D shaft x 10) and Viper 34 x 12 wheels (wheels-all: WHEEL=viper wheel_49x30.py).
Thin floor on the bed, motors sit right on it (axle 9.7 up, ~7 mm under the floor to the ground), separator wall between the motors.
Motors IN LINE on one axle, back to back, gearboxes out to the edges; wheels sit in notches at the side edges, outer
face flush with the body. Holder = one long slit ring shaped to the can (flats top/bottom) with gearbox clearance;
a 1 mm lip in the middle stops each can back, centre slot open on top for the motor wires. 4 x M2 x 8 pinch screws
from the rear (clearance in the rear ear, self-tap in the front ear). The slit keeps a 0.4 mm printed skin so the
bore roof bridges cleanly: cut it with a knife after printing. Motors slide in from the side notches, can first,
before the wheels. Cytron MOTION 2350 Pro (95.2 x 57.2) screws on top: 4 posts, M3 self-tap holes 72 x 48 apart
(Cytron drawing), board 1.5 mm above the wheels. x forward, y left, z up, floor bottom z = 0 (1 mm clearance)."""
import os, re, glob, subprocess
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType, set_circular_segments
set_circular_segments(64)
HERE = os.path.dirname(os.path.abspath(__file__))
CAN_D, CAN_F, CAN_L, GB_W, GB_H, GB_L, SH_L = 15.5, 12.0, 26.7, 13.0, 12.0, 11.0, 10.0   # PULSE 850
WD, WW, CLR = 34.0, 12.0, 1.0                     # wheel, ground clearance under the floor
AZ = 1.26 + 2.0 + CAN_F / 2 + 0.1                 # floor + ring wall + half can: motor sits right on the floor (9.7)
XA = 11.0                                         # axle x (both motors)
CB, LT = 2.3, 1.2                                 # centre wire slot half width, can-back lip
Y0 = CB + LT                                      # can back |y|
GF = Y0 + CAN_L + GB_L                            # gearbox face |y|
WY0 = GF + 0.3                                    # wheel inner face |y|
SW = WY0 + WW                                     # wheel outer face |y|
S = 47.6 + 1.2                                    # body half width = board edge + wall (wheels stick out past it)
RE = WY0 - 2.5                                    # holder outer end |y|
WT, FL, H = 2.0, 1.26, 18.5                        # wall (2 mm, sturdy), floor, wall height
PT = 2.0                                          # flat bottom plate thickness
XR, RB, XF, FW = -18.0, 4.0, 37.0, 3.0            # rear face, rear bar, front wall inner face, front wall (board 57.2 fits)
BL, BH = 12.0, 8.0                               # blade length, blade height at the front wall
TIP, BT = XF + FW + BL, S - 11                    # blade tip x, tip half width
RW = 2.0                                          # ring wall
FZ = FL                                           # floor on the bed
BAT_H = 20.4                                      # GNB battery thickness 0.8 in (lies on the motor holder ears)
ZB, BXC, HX, HY = AZ + CAN_F / 2 + 0.1 + RW + 4 + BAT_H + 1.0, XA, 24.0, 36.0     # board underside, board centre x, hole half spacings


def box(x0, x1, y0, y1, z0, z1): return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cyl(x, y, z0, z1, d): return Manifold.cylinder(z1 - z0, d / 2).translate([x, y, z0])
def xz(cs, y0, y1): return Manifold.extrude(cs, y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])   # (x, z) profile along y
def disc(x, d): return CrossSection.circle(d / 2).translate([x, AZ])
def rect(x0, x1, z0, z1): return CrossSection.square([x1 - x0, z1 - z0]).translate([x0, z0])


def can_p(d, f): return disc(XA, d) ^ rect(XA - 9, XA + 9, AZ - f / 2, AZ + f / 2)
def gb_p(c=0.0): return rect(XA - GB_W / 2 - c, XA + GB_W / 2 + c, AZ - GB_H / 2 - c / 2, AZ + GB_H / 2 + c / 2)


def holder():                                     # one slit ring for both motors, in line
    bore = can_p(CAN_D + 0.2, CAN_F + 0.2) + gb_p(0.2)
    roof = AZ + CAN_F / 2 + 0.1; top = roof + RW
    outer = bore.offset(RW, JoinType.Round) + rect(XA - CAN_D / 2 - 0.1 - RW, XA + CAN_D / 2 + 0.1 + RW, FZ - FL, AZ)
    outer += rect(XA - 3.6, XA + 3.6, top - 1, top + 4)                                     # ears
    m = xz(outer, -RE, RE) - xz(bore, Y0, RE + 1) - xz(bore, -RE - 1, -Y0)
    m -= xz(can_p(CAN_D - 2, CAN_F - 2), -Y0 - 1, Y0 + 1)                                    # 1 mm lips stop the can backs
    m -= box(XA - 6.75, XA + 6.75, -CB, CB, AZ - 5, 60)                                      # wire slot
    m += box(XA - 6.75, XA + 6.75, -0.6, 0.6, AZ - 5, top)                                   # separator between the motors
    for y0 in (0.6, -4.8): m -= box(XA, XA + 12, y0, y0 + 4.2, FZ + 1, AZ + 4)
    for y0 in (0.6, -4.8): m -= box(XA - 5, XA + 5, y0, y0 + 4.2, AZ, 60)                    # wire windows, top              # wire windows, front face, each side of the separator
    m -= Manifold.cylinder(4, 2.8, -1, 24).rotate([90, 0, 0]).translate([XA, 2, AZ])           # 5.6 mm hole through the separator: 2 thick wires
    m -= xz(rect(XA - 0.6, XA + 0.6, roof + 0.4, top + 6), -RE - 1, RE + 1)                  # slit over a 0.4 skin (cut after printing)
    for y in (9, 24, -9, -24):                                                               # M2 pinch screws from the rear
        m -= Manifold.cylinder(5, 1.15).rotate([0, 90, 0]).translate([XA - 5, y, top + 2])
        m -= Manifold.cylinder(5, 0.8).rotate([0, 90, 0]).translate([XA, y, top + 2])
    return m


def chassis():
    m = box(XR, XF + FW, -S, S, FZ - FL, FZ)                                                 # raised floor, motors sit on it
    SB = AZ - WD / 2 + 0.5                                                                  # flat base 0.5 mm above the ground, level, wheels touch
    m += box(XR, XF + FW, -S, S, SB, SB + PT)                                                # flat solid bottom plate (prints on the bed)
    for s in (1, -1): m += box(XR, XF + FW, s * S - (WT if s > 0 else 0), s * S + (0 if s > 0 else WT), SB, H)
    for y in (0, 14, -14, 28, -28): m += box(XR, XF + FW, y - 1.0, y + 1.0, SB, FZ - FL)     # 2 mm ribs between plate and floor
    m += box(XR, XR + RB, -S, S, SB, H) + box(XF, XF + FW, -S, S, SB, H)
    m += Manifold.hull(Manifold.compose([box(XF + FW - 0.01, XF + FW, -S, S, SB, BH), box(TIP - 0.01, TIP, -BT, BT, SB, SB + 0.6)]))   # scoop: sharp wedge, flat bottom 0.5 mm off the ground
    for x0, x1 in ((XR + RB + 2, XA - 11.85), (XA + 11.85, XF - 2)): m -= box(x0, x1, -31, 31, -1, FL + 1)   # floor lightening windows
    m += holder()
    for x in (BXC - HX, BXC + HX):                                                          # MOTION 2350 Pro posts
        for y in (HY, -HY): m += cyl(x, y, 0, ZB, 6) + box(x - 1, x + 1, *((y, S - 1) if y > 0 else (1 - S, y)), 0, H)   # + web to the side wall
    for a, b in ((WY0 - 1.2, SW + 1), (-SW - 1, 1.2 - WY0)):                                  # wheel notches at the edges
        m -= box(XA - WD / 2 - 1.5, XA + WD / 2 + 1.5, a, b, -20, H + 1)
    for y in (20, -20): m -= box(XF - 1, XF + FW + 1, y - 6.5, y + 6.5, BH + 1.5, BH + 9.5)  # front sensor windows
    for x in (BXC - HX, BXC + HX):
        for y in (HY, -HY): m -= cyl(x, y, ZB - 10, ZB + 1, 2.6)                            # M3 self-tap
    for x in (XF + FW / 2, XR + RB / 2):
        for y in (30, -30): m -= cyl(x, y, H - 8, H + 1, 2.6)                               # lid screw holes
    return m


def motor(s):                                      # can back at |y| = Y0, gearbox face at GF
    m = xz(can_p(CAN_D, CAN_F), Y0, Y0 + CAN_L) + xz(gb_p(), Y0 + CAN_L, GF) + xz(disc(XA, 3.0), GF, GF + SH_L)
    return m if s > 0 else m.mirror([0, 1, 0])


CH = chassis()
MOT = motor(1) + motor(-1)
WHEELS = xz(disc(XA, WD), -SW, -WY0) + xz(disc(XA, WD), WY0, SW)
BOARD = box(BXC - 28.6, BXC + 28.6, -47.6, 47.6, ZB, ZB + 1.6)
if __name__ == '__main__':
    b = CH.bounding_box()
    sweep = can_p(CAN_D, CAN_F) + gb_p()          # motor slid in from the side notch, can first
    path = xz(sweep, Y0, S + 50) + xz(sweep, -S - 50, -Y0)
    print('size', [round(b[i + 3] - b[i], 1) for i in range(3)], 'parts', len(CH.decompose()), '| motors^ch', round((MOT ^ CH).volume(), 2),
          'wheels^ch', round((WHEELS ^ CH).volume(), 2), 'board^ch', round((BOARD ^ CH).volume(), 2), 'board^wheels', round((BOARD ^ WHEELS).volume(), 2),
          '| insert path^ch', round((path ^ CH).volume(), 2), '| wheel bottom z', AZ - WD / 2, '| board z', ZB)
    me = CH.to_mesh(); V = np.asarray(me.vert_properties)[:, :3]; T = V[np.asarray(me.tri_verts)].astype('<f4')
    r = np.zeros(len(T), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); r['v'] = T
    stl = os.path.join(HERE, 'sumo_pulse850_chassis.stl'); open(stl, 'wb').write(b'\0' * 80 + np.uint32(len(T)).tobytes() + r.tobytes())
    for g in glob.glob(os.path.join(HERE, '*.gcode')): os.remove(g)
    gc = os.path.join(HERE, 'sumo_pulse850_chassis.gcode')
    subprocess.run(['prusa-slicer', '--export-gcode', '--load', os.path.join(HERE, 'cr6se_petg_fast.ini'), '--layer-height', '0.32', '--perimeters', '2',
                    '--fill-density', '15%', '--fill-pattern', 'grid', '--top-solid-layers', '3', '--bottom-solid-layers', '3', '--retract-lift', '0', '--solid-infill-below-area', '0', '--gcode-resolution', '0.05', '--external-perimeter-speed', '60', '--small-perimeter-speed', '80', '--perimeter-speed', '120', '--solid-infill-speed', '140', '--top-solid-infill-speed', '100', '--gap-fill-speed', '100', '--first-layer-speed', '50', '--default-acceleration', '2000', '--perimeter-acceleration', '2000', '--external-perimeter-acceleration', '2000', '--infill-acceleration', '2000', '--solid-infill-acceleration', '2000', '--top-solid-infill-acceleration', '2000',
                    '--center', '117.5,117.5', '--output', gc, stl], check=True, capture_output=True)
    t = re.search(r'estimated printing time \(normal mode\) = ([^\n]+)', open(gc).read()).group(1)
    out = os.path.join(HERE, 'sumo_pulse850_chassis_PETG_' + ''.join(n + u for n, u in re.findall(r'(\d+)([dhm])', t)) + '.gcode'); os.replace(gc, out)
    print(os.path.basename(out), re.search(r'filament used \[g\] = ([\d.]+)', open(out).read()[-300000:]).group(1), 'g')
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    L = np.array([0.4, -0.5, 0.8]) / np.linalg.norm([0.4, -0.5, 0.8]); fig = plt.figure(figsize=(14, 6.5)); G = (0.72, 0.74, 0.77)
    for k, (items, view, title) in enumerate((([(CH, G)], (38, -125), 'Chassis (one piece, motor holders built in)'),
                                              ([(CH, G), (WHEELS, (0.12, 0.12, 0.12)), (MOT, (0.95, 0.75, 0.2)), (BOARD, (0.25, 0.45, 0.75))], (32, -50),
                                               'With 2 x PULSE 850, 34 x 12 wheels, MOTION 2350 Pro on top'))):
        ax = fig.add_subplot(1, 2, k + 1, projection='3d'); TT, CC = [], []
        for mm, col in items:
            me = mm.to_mesh(); V = np.asarray(me.vert_properties)[:, :3]; T = V[np.asarray(me.tri_verts)]
            n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            TT.append(T); CC.append(np.clip(np.outer(0.4 + 0.6 * np.abs(n @ L), col), 0, 1))
        ax.add_collection3d(Poly3DCollection(np.concatenate(TT), facecolors=np.concatenate(CC), edgecolors='none'))
        ax.set_xlim(-35, 75); ax.set_ylim(-55, 55); ax.set_zlim(-35, 75); ax.set_box_aspect((1, 1, 1), zoom=1.35); ax.view_init(*view); ax.axis('off')
        ax.set_title(title, fontsize=10)
    fig.suptitle(f'Small sumo, PULSE 850 in line: {b[3] - b[0]:.0f} x {b[4] - b[1]:.0f} mm, board posts 72 x 48 (M3)', fontsize=11)
    plt.tight_layout(); plt.savefig(os.path.join(HERE, 'preview.png'), dpi=100)

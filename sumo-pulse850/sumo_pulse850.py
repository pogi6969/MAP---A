#!/usr/bin/env python3
"""Minimal sumo chassis, ONE PIECE, < 1 h print: 2 x PULSE 850 in line (can 15.5 round / 12 flats x 26.7, gearbox
13 x 12 x 11, 3 mm D shaft x 10), Viper 34 x 12 wheels in edge notches (wheels-all: WHEEL=viper wheel_49x30.py),
Cytron MOTION 2350 Pro (95.2 x 57.2) on 4 posts, M3 self-tap 88 x 48 apart (LEGO pitch, assumed), 1.5 mm above the wheels.
Open rib frame (no floor plate). Holder: centre block (separator wall between the motors, 1 mm lips stop the can backs, wire pockets open on top) +
a ring on each gearbox. Slit rings, M2 x 8 pinch screws from the rear (clearance in the rear ear, self-tap in the
front ear); each slit keeps a 0.4 mm printed skin so the bore roof bridges: cut it with a knife after printing.
Motors slide in from the side notches, can first, before the wheels. Front = low wedge blade.
x forward, y left, z up, axle at x = 0, floor bottom z = 0 (1 mm ground clearance)."""
import os, re, glob, subprocess
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType, set_circular_segments
set_circular_segments(32)
HERE = os.path.dirname(os.path.abspath(__file__))
CAN_D, CAN_F, CAN_L, GB_W, GB_H, GB_L, SH_L = 15.5, 12.0, 26.7, 13.0, 12.0, 11.0, 10.0   # PULSE 850
WD, WW, CLR = 34.0, 12.0, 1.0                     # wheel, ground clearance
AZ = WD / 2 - CLR                                 # axle height (16)
SP, LT, Y0 = 0.6, 1.0, 3.2                        # separator half thickness, can-back lip, can back |y|
GF = Y0 + CAN_L + GB_L                            # gearbox face |y|
WY0 = GF + 0.3                                    # wheel inner face |y|
S = WY0 + WW                                      # half width (wheel outer face flush)
YC, R0, R1 = Y0 + 7, GF - 9.5, GF - 2.5          # centre block |y| < YC, gearbox ring |y| R0..R1
RW, WT, FL, HR = 1.6, 1.6, 1.26, 5.0              # ring wall, rim wall, floor, rim height
XB, XW, BL, BH = -28.6, 19.5, 10.0, 6.0          # rear face, blade back face, blade length, blade height
ZB, HX, HY = AZ + WD / 2 + 1.5, 24.0, 44.0        # board underside, hole half spacings


def box(x0, x1, y0, y1, z0, z1): return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cyl(x, y, z0, z1, d): return Manifold.cylinder(z1 - z0, d / 2, -1, 24).translate([x, y, z0])
def xz(cs, y0, y1): return Manifold.extrude(cs, y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])   # (x, z) profile along y
def disc(d): return CrossSection.circle(d / 2).translate([0, AZ])
def rect(x0, x1, z0, z1): return CrossSection.square([x1 - x0, z1 - z0]).translate([x0, z0])
def can_p(d, f): return disc(d) ^ rect(-9, 9, AZ - f / 2, AZ + f / 2)
def gb_p(c=0.0): return rect(-GB_W / 2 - c, GB_W / 2 + c, AZ - GB_H / 2 - c / 2, AZ + GB_H / 2 + c / 2)
BORE = can_p(CAN_D + 0.2, CAN_F + 0.2) + gb_p(0.2)
ROOF = AZ + CAN_F / 2 + 0.1; TOP = ROOF + RW


def ring(y0, y1, screws):                         # slit ring block, ears, M2 pinch screws from the rear
    o = BORE.offset(RW, JoinType.Round) + rect(-CAN_D / 2 - 0.1 - RW, CAN_D / 2 + 0.1 + RW, 0, AZ) + rect(-3.6, 3.6, TOP - 1, TOP + 4)
    m = xz(o, y0, y1) - xz(rect(-0.6, 0.6, ROOF + 0.4, TOP + 6), y0 - 1, y1 + 1)
    for y in screws:
        m -= Manifold.cylinder(5, 1.15).rotate([0, 90, 0]).translate([-5, y, TOP + 2]) + Manifold.cylinder(5, 0.8).rotate([0, 90, 0]).translate([0, y, TOP + 2])
    return m


def holder():
    rm = (R0 + R1) / 2
    m = ring(-YC, YC, (Y0 + 4, -Y0 - 4)) + ring(R0, R1, (rm,)) + ring(-R1, -R0, (-rm,))
    m -= xz(BORE, Y0, R1 + 1) + xz(BORE, -R1 - 1, -Y0)
    for a, b in ((SP, Y0 + 1), (-Y0 - 1, -SP)): m -= xz(can_p(CAN_D - 2, CAN_F - 2), a, b)  # 1 mm lips, terminals pass
    for a, b in ((SP, Y0 - LT), (LT - Y0, -SP)): m -= box(-6.75, 6.75, a, b, AZ - 5, 60)    # wire pockets, separator between
    return m


def chassis():                                    # open rib frame (no floor plate): rear rim, spine, side ribs, axle rib, blade
    m = box(XB, XB + WT, -S, S, 0, HR)
    for y in (0, 37, -37): m += box(XB, XW, y - WT / 2, y + WT / 2, 0, HR)
    m += Manifold.hull(Manifold.compose([box(XW, XW + 0.01, -S, S, 0, BH), box(XW + BL - 0.01, XW + BL, 8 - S, S - 8, 0, 0.8)]))   # blade
    m += holder() + box(-WT / 2, WT / 2, -R0, R0, 0, 8)
    for x in (-HX, HX):
        for y in (HY, -HY): m += cyl(x, y, 0, ZB, 6)
    for y in (37, -37): m += box(-HX - WT / 2, -HX + WT / 2, min(y, np.sign(y) * HY), max(y, np.sign(y) * HY), 0, HR)   # rear post webs
    for a, b in ((WY0 - 1.2, S + 1), (-S - 1, 1.2 - WY0)): m -= box(-WD / 2 - 1.5, WD / 2 + 1.5, a, b, -1, 40)   # wheel clearance
    for x in (-HX, HX):
        for y in (HY, -HY): m -= cyl(x, y, ZB - 10, ZB + 1, 2.6)                               # M3 self-tap
    return m


def motor(s):                                     # can back at |y| = Y0, gearbox face at GF
    m = xz(can_p(CAN_D, CAN_F), Y0, Y0 + CAN_L) + xz(gb_p(), Y0 + CAN_L, GF) + xz(disc(3.0), GF, GF + SH_L)
    return m if s > 0 else m.mirror([0, 1, 0])


CH = chassis()
MOT = motor(1) + motor(-1)
WHEELS = xz(disc(WD), -S, -WY0) + xz(disc(WD), WY0, S)
BOARD = box(-28.6, 28.6, -47.6, 47.6, ZB, ZB + 1.6)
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
                    '--fill-density', '8%', '--fill-pattern', 'lightning', '--top-solid-layers', '2', '--bottom-solid-layers', '2', '--retract-lift', '0', '--solid-infill-below-area', '0', '--gcode-resolution', '0.05',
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
        ax.set_xlim(-55, 55); ax.set_ylim(-55, 55); ax.set_zlim(-40, 70); ax.set_box_aspect((1, 1, 1), zoom=1.35); ax.view_init(*view); ax.axis('off')
        ax.set_title(title, fontsize=10)
    fig.suptitle(f'Mini sumo, PULSE 850 in line + separator: {b[3] - b[0]:.0f} x {b[4] - b[1]:.0f} mm, board posts 88 x 48 (M3)', fontsize=11)
    plt.tight_layout(); plt.savefig(os.path.join(HERE, 'preview.png'), dpi=100)

#!/usr/bin/env python3
"""Small sumo chassis in the style of the grey reference (box, low wedge blade, 2 front sensor windows, top screw holes,
5 mm rear bar), ONE PIECE with the motor holders, for 2 x PULSE 850 (can 15.5 round / 12 across the flats x 26.7,
gearbox 13 x 12 x 11, 3 mm D shaft x 10) and Viper 34 x 12 wheels (wheels-all: WHEEL=viper wheel_49x30.py).
Motors staggered 19 mm (cans side by side, terminals free) so the robot stays 97 wide; wheels run in floor wells
inside the side walls. Holders = slit rings shaped to the can (flats top/bottom) with gearbox clearance, lip stops the can
shoulder; 2 x M2 x 8 pinch screws per ring (clearance in the head-side ear, self-tap in the other). The slit keeps a
0.4 mm printed skin so the bore roof bridges cleanly: cut it with a knife after printing. Motor: lay it in the middle,
slide it out gearbox first, before the wheels.
Cytron MOTION 2350 Pro (95.2 x 57.2) screws on top: 4 posts, M3 self-tap holes 88 x 48 apart (LEGO pitch, assumed),
board 1.5 mm above the wheels. x forward, y left, z up, floor bottom z = 0 (1 mm ground clearance)."""
import os, re, glob, subprocess
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType, set_circular_segments
set_circular_segments(64)
HERE = os.path.dirname(os.path.abspath(__file__))
CAN_D, CAN_F, CAN_L, GB_W, GB_H, GB_L, SH_L = 15.5, 12.0, 26.7, 13.0, 12.0, 11.0, 10.0   # PULSE 850
WD, WW, CLR = 34.0, 12.0, 1.0                     # wheel, ground clearance under the floor
AZ = WD / 2 - CLR                                 # axle height (16)
GF = 27.0                                         # gearbox face |y|
AXR, AXL = 3.0, 22.0                              # right (y<0) / left (y>0) motor axis x: staggered 19
S, WT, FL, H = 48.5, 2.0, 1.6, 24.0               # half width, wall, floor, wall height
XR, RB, XF, FW = -21.0, 5.0, 41.0, 5.0            # rear face, rear bar, front wall inner face, front wall
BL, BH = 18.0, 12.0                               # blade length, blade height at the front wall
TIP, BT = XF + FW + BL, 37.5                      # blade tip x, tip half width
RW, RY0, RY1, LIP = 2.0, 3.5, 17.5, 1.5           # ring wall, ring |y| range, stop lip
ZB, BXC, HX, HY = AZ + WD / 2 + 1.5, 15.0, 24.0, 44.0   # board underside, board centre x, hole half spacings


def box(x0, x1, y0, y1, z0, z1): return Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0])
def cyl(x, y, z0, z1, d): return Manifold.cylinder(z1 - z0, d / 2).translate([x, y, z0])
def xz(cs, y0, y1): return Manifold.extrude(cs, y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0])   # (x, z) profile along y
def disc(x, d): return CrossSection.circle(d / 2).translate([x, AZ])
def rect(x0, x1, z0, z1): return CrossSection.square([x1 - x0, z1 - z0]).translate([x0, z0])


def holder(ax, s):                                # slit ring for the right (s=-1) or left (s=+1) motor
    can = disc(ax, CAN_D + 0.2) ^ rect(ax - 9, ax + 9, AZ - CAN_F / 2 - 0.1, AZ + CAN_F / 2 + 0.1)
    gb = rect(ax - GB_W / 2 - 0.2, ax + GB_W / 2 + 0.2, AZ - GB_H / 2 - 0.1, AZ + GB_H / 2 + 0.1)
    roof = AZ + CAN_F / 2 + 0.1; top = roof + RW
    outer = (can + gb).offset(RW, JoinType.Round) + rect(ax - CAN_D / 2 - 0.1 - RW, ax + CAN_D / 2 + 0.1 + RW, 0, AZ)
    outer += rect(ax - 3.6, ax + 3.6, top - 1, top + 4)                                     # ears
    y0, y1 = (RY0, RY1) if s > 0 else (-RY1, -RY0)
    yl = RY1 - LIP if s > 0 else LIP - RY1                                                  # lip: stops the can shoulder, gearbox passes
    m = xz(outer, y0, y1) - xz(gb, y0 - 1, y1 + 1) - (xz(can, y0 - 1, yl) if s > 0 else xz(can, yl, y1 + 1))
    m -= xz(rect(ax - 0.6, ax + 0.6, roof + 0.4, top + 6), y0 - 1, y1 + 1)                 # slit over a 0.4 skin (cut after printing)
    for y in (y0 + 3.5, y1 - 3.5):                                                          # M2 pinch screws
        for x0, r in (((ax, 1.15), (ax - 5, 0.8)) if s > 0 else ((ax - 5, 1.15), (ax, 0.8))):
            m -= Manifold.cylinder(5, r).rotate([0, 90, 0]).translate([x0, y, top + 2])
    return m


def chassis():
    m = box(XR, XF + FW, -S, S, 0, FL)
    for s in (1, -1): m += box(XR, XF + FW, s * S - (WT if s > 0 else 0), s * S + (0 if s > 0 else WT), 0, H)
    m += box(XR, XR + RB, -S, S, 0, H) + box(XF, XF + FW, -S, S, 0, H)
    m += Manifold.hull(Manifold.compose([box(XF + FW - 0.01, XF + FW, -S, S, 0, BH), box(TIP - 0.01, TIP, -BT, BT, 0, 0.8)]))
    m += holder(AXR, -1) + holder(AXL, 1)
    for x in (BXC - HX, BXC + HX):                                                          # MOTION 2350 Pro posts
        for y in (HY, -HY): m += cyl(x, y, 0, ZB, 7)
    for ax, s in ((AXR, -1), (AXL, 1)):                                                     # wheel wells
        a, b = GF + 0.3 - 1.2, GF + 0.3 + WW + 0.4
        m -= box(ax - WD / 2 - 1.5, ax + WD / 2 + 1.5, *((a, b) if s > 0 else (-b, -a)), -1, FL + 1)
    for y in (20, -20): m -= box(XF - 1, XF + FW + 1, y - 6.5, y + 6.5, BH + 1.5, BH + 9.5)  # front sensor windows
    for x in (BXC - HX, BXC + HX):
        for y in (HY, -HY): m -= cyl(x, y, ZB - 10, ZB + 1, 2.6)                            # M3 self-tap
    for x in (XF + FW / 2, XR + RB / 2):
        for y in (30, -30): m -= cyl(x, y, H - 8, H + 1, 2.6)                               # lid screw holes
    return m


def motor(ax, s):                                  # can + gearbox + shaft, gearbox face at |y| = GF
    can = xz((disc(ax, CAN_D) ^ rect(ax - 9, ax + 9, AZ - CAN_F / 2, AZ + CAN_F / 2)), GF - GB_L - CAN_L, GF - GB_L)
    gb = xz(rect(ax - GB_W / 2, ax + GB_W / 2, AZ - GB_H / 2, AZ + GB_H / 2), GF - GB_L, GF)
    sh = xz(disc(ax, 3.0), GF, GF + SH_L)
    m = can + gb + sh
    return m if s > 0 else m.mirror([0, 1, 0])


CH = chassis()
MOT = motor(AXR, -1) + motor(AXL, 1)
WHEELS = xz(disc(AXR, WD), -(GF + 0.3 + WW), -(GF + 0.3)) + xz(disc(AXL, WD), GF + 0.3, GF + 0.3 + WW)
BOARD = box(BXC - 28.6, BXC + 28.6, -47.6, 47.6, ZB, ZB + 1.6)
if __name__ == '__main__':
    b = CH.bounding_box()
    ML = SH_L + GB_L + CAN_L + 2                  # motor + terminals: laid in from above, then slid out gearbox first
    gbp = lambda x: rect(x - GB_W / 2, x + GB_W / 2, AZ - GB_H / 2, AZ + GB_H / 2)
    path = (box(AXR - CAN_D / 2, AXR + CAN_D / 2, -RY0, -RY0 + ML, AZ - 6, 60) + box(AXL - CAN_D / 2, AXL + CAN_D / 2, RY0 - ML, RY0, AZ - 6, 60)
            + xz(gbp(AXR), -GF, -RY0 + 1) + xz(gbp(AXL), RY0 - 1, GF))
    print('size', [round(b[i + 3] - b[i], 1) for i in range(3)], 'parts', len(CH.decompose()), '| motors^ch', round((MOT ^ CH).volume(), 2),
          'wheels^ch', round((WHEELS ^ CH).volume(), 2), 'board^ch', round((BOARD ^ CH).volume(), 2), 'board^wheels', round((BOARD ^ WHEELS).volume(), 2),
          '| insert path^ch', round((path ^ CH).volume(), 2), '| wheel bottom z', AZ - WD / 2, '| board z', ZB)
    me = CH.to_mesh(); V = np.asarray(me.vert_properties)[:, :3]; T = V[np.asarray(me.tri_verts)].astype('<f4')
    r = np.zeros(len(T), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]); r['v'] = T
    stl = os.path.join(HERE, 'sumo_pulse850_chassis.stl'); open(stl, 'wb').write(b'\0' * 80 + np.uint32(len(T)).tobytes() + r.tobytes())
    for g in glob.glob(os.path.join(HERE, '*.gcode')): os.remove(g)
    gc = os.path.join(HERE, 'sumo_pulse850_chassis.gcode')
    subprocess.run(['prusa-slicer', '--export-gcode', '--load', os.path.join(HERE, 'cr6se_petg_fast.ini'), '--layer-height', '0.32', '--perimeters', '2',
                    '--fill-density', '8%', '--fill-pattern', 'lightning', '--top-solid-layers', '3', '--bottom-solid-layers', '3',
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
        ax.set_xlim(-30, 70); ax.set_ylim(-50, 50); ax.set_zlim(-30, 70); ax.set_box_aspect((1, 1, 1), zoom=1.35); ax.view_init(*view); ax.axis('off')
        ax.set_title(title, fontsize=10)
    fig.suptitle(f'Small sumo, PULSE 850: {b[3] - b[0]:.0f} x {b[4] - b[1]:.0f} mm, board posts 88 x 48 (M3)', fontsize=11)
    plt.tight_layout(); plt.savefig(os.path.join(HERE, 'preview.png'), dpi=100)

#!/usr/bin/env python3
"""LineaViper X8 (8-channel) - the latest Viper design (PULSE 850 motors, clamps, F1 rear wing with MR.D DRACOBOTS)
with the front arms set for the X8 board (+-62 mm) and an X8 sensor holder: centre window for the 8 sensors and two rows
of board screw slots on 2 raised rails (the board sits RAISE mm up, gap underneath). Files: chassis, X8 holder, 2 motor clamps, all items on one bed (STL / 3MF / G-code)."""
from manifold3d import CrossSection, Manifold
import linea_viper_multi as lv
import linea_viper_pulse850 as p8

WIN_W, WIN_D, DEPTH, ROW, S0 = 96.0, 12.0, 28.0, 10.5, 6.0
RAISE, RAIL_W = 5.0, 7.0                            # board sits on 2 rails this high: gap under the board, slots go through


def x8_holder(A, raise_=None):                      # along x, centred, like lv.crossbar
    R = RAISE if raise_ is None else raise_
    c = lv.rect(-A - 6, A + 6, -DEPTH / 2, DEPTH / 2) - lv.rect(-WIN_W / 2, WIN_W / 2, -WIN_D / 2, WIN_D / 2)
    rails = CrossSection()
    for y in (ROW, -ROW): rails += lv.rect(-(A - 3), A - 3, y - RAIL_W / 2, y + RAIL_W / 2)    # raised rails along the slot rows
    slots = CrossSection()
    for s in (1, -1):
        for dy in (-lv.PITCH / 2, lv.PITCH / 2): c -= lv.circ(s * A, dy, 3.4)        # M3 to the chassis arms
        for y in (ROW, -ROW): slots += CrossSection.batch_hull([lv.circ(s * S0, y, 3.4), lv.circ(s * (A - 7), y, 3.4)])
    m = Manifold.extrude(c, lv.T)
    if R > 0: m += Manifold.extrude(rails, R).translate([0, 0, lv.T - 0.01])
    return m - Manifold.extrude(slots, lv.T + R + 2).translate([0, 0, -1])         # board screw slots through plate and rails


if __name__ == '__main__':
    print('X8 arms at +-', lv.VERSIONS['X8'][0], '| holder window', WIN_W, 'x', WIN_D, '| board raised', RAISE, 'mm on rails', '| board screws any spacing', 2 * S0, '-', 2 * (lv.VERSIONS['X8'][0] - 7))
    p8.build('X8', x8_holder, 'X8_holder', 'preview_X8_PULSE850.png')

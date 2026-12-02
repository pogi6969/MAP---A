#!/usr/bin/env python3
"""LineaViper X8 (8-channel) - the latest Viper design (PULSE 850 motors, clamps, F1 rear wing with MR.D DRACOBOTS)
with the front arms set for the X8 board (+-62 mm) and an X8 sensor holder: centre window for the 8 sensors and two rows
of board screw slots; the screw parts are only 2 mm thick (nut grooves under the slots, head seats at the arm holes). Files: chassis, X8 holder, 2 motor clamps, all items on one bed (STL / 3MF / G-code)."""
from manifold3d import CrossSection, Manifold
import linea_viper_multi as lv
import linea_viper_pulse850 as p8

WIN_W, WIN_D, DEPTH, ROW, S0 = 96.0, 12.0, 30.0, 10.5, 6.0
THIN, NUT_W = 2.0, 5.9                              # plate left at the screws | M3 nut groove width (5.5 flats: nut can't turn)


def x8_holder(A):                                   # along x, centred, like lv.crossbar; z = 0 sits on the arms, board on top
    c = lv.rect(-A - 6, A + 6, -DEPTH / 2, DEPTH / 2) - lv.rect(-WIN_W / 2, WIN_W / 2, -WIN_D / 2, WIN_D / 2)
    groove, seat = CrossSection(), CrossSection()
    for s in (1, -1):
        for dy in (-lv.PITCH / 2, lv.PITCH / 2): c -= lv.circ(s * A, dy, 3.4)        # M3 to the chassis arms
        seat += CrossSection.batch_hull([lv.circ(s * A, -lv.PITCH / 2, 6.8), lv.circ(s * A, lv.PITCH / 2, 6.8)])
        for y in (ROW, -ROW):
            c -= CrossSection.batch_hull([lv.circ(s * S0, y, 3.4), lv.circ(s * (A - 7), y, 3.4)])
            x0, x1 = sorted((s * (S0 - 3), s * (A - 4)))
            groove += lv.rect(x0, x1, y - NUT_W / 2, y + NUT_W / 2)
    m = Manifold.extrude(c, lv.T)
    m -= Manifold.extrude(groove, THIN + 1).translate([0, 0, -1])              # board screw slots: nut groove underneath, THIN left
    return m - Manifold.extrude(seat, lv.T - THIN + 1).translate([0, 0, THIN])  # arm screws: head seat on top, THIN left

if __name__ == '__main__':
    print('X8 arms at +-', lv.VERSIONS['X8'][0], '| holder window', WIN_W, 'x', WIN_D, '| board screws any spacing', 2 * S0, '-', 2 * (lv.VERSIONS['X8'][0] - 7))
    p8.build('X8', x8_holder, 'X8_holder', 'preview_X8_PULSE850.png')

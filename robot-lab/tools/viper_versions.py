"""Plate (arms) + sensor holder outlines of the latest LineaViper X chassis (PULSE 850) for each board, in simulator
coordinates (x forward from the axle, y = robot's right): X4 / X16 crossbar, X8 holder with the sensor window."""
import os, sys, json, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'linea-viper'))
import linea_viper_multi as lv, linea_viper_pulse850 as p8, linea_viper_x8_pulse850 as x8
MX, YC, AHEAD = p8.MX, lv.YC, 124.1
yl = 2 * YC - p8.YH
lv.HOLES = [h for h in lv.HOLES if abs(h[2] - 2.7) > 0.01] + [(MX - p8.S / 2, p8.YH, 3.3), (MX + p8.S / 2, p8.YH, 3.3), (MX - p8.S / 2, yl, 3.3), (MX + p8.S / 2, yl, 3.3)]
P = lambda cs, f: [np.round(f(np.asarray(q)), 1).tolist() for q in cs.to_polygons()]
out = {}
for n, ver in ((4, 'X4'), (8, 'X8'), (16, 'X16')):
    A, s0 = lv.VERSIONS[ver]
    cb = x8.x8_holder(A) if ver == 'X8' else lv.crossbar(A, s0)
    out[n] = {'plate': P(lv.chassis(A).project().simplify(0.15), lambda q: np.c_[q[:, 0] - MX, YC - q[:, 1]]),
              'crossbar': P(cb.project().simplify(0.15), lambda q: np.c_[AHEAD + q[:, 1], q[:, 0]])}
    print(ver, 'arms +-', A, '| plate loops', len(out[n]['plate']), '| holder loops', len(out[n]['crossbar']))
json.dump(out, open(os.path.join(ROOT, 'robot-lab/assets/viper_versions.json'), 'w'), separators=(',', ':'))

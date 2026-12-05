#!/bin/bash
# Rough Bambu A1 time estimate in PrusaSlicer (A1 PLA speeds/accels, 0.28 mm layers, 2 walls, 5% lightning infill, 2 top/bottom layers). Usage: ./a1_estimate.sh model.stl
prusa-slicer --export-gcode --load "$(dirname "$0")/../sumo-pulse850/cr6se_petg_fast.ini" --bed-shape 0x0,256x0,256x256,0x256 --max-print-height 256 \
  --layer-height 0.28 --first-layer-height 0.2 --perimeters 2 --fill-density 5% --fill-pattern lightning --top-solid-layers 2 --bottom-solid-layers 2 \
  --max-volumetric-speed 21 --perimeter-speed 300 --external-perimeter-speed 200 --infill-speed 270 --solid-infill-speed 250 --top-solid-infill-speed 250 \
  --gap-fill-speed 250 --small-perimeter-speed 150 --bridge-speed 80 --travel-speed 700 --first-layer-speed 50 \
  --default-acceleration 10000 --perimeter-acceleration 10000 --external-perimeter-acceleration 5000 --infill-acceleration 10000 --solid-infill-acceleration 7000 \
  --top-solid-infill-acceleration 2000 --bridge-acceleration 5000 --first-layer-acceleration 500 --travel-acceleration 10000 \
  --machine-limits-usage time_estimate_only --machine-max-acceleration-x 12000 --machine-max-acceleration-y 12000 --machine-max-acceleration-extruding 12000 \
  --machine-max-acceleration-travel 12000 --machine-max-feedrate-x 500 --machine-max-feedrate-y 500 --machine-max-jerk-x 9 --machine-max-jerk-y 9 \
  --solid-infill-below-area 15 --no-extra-perimeters --start-gcode "G28" --end-gcode "M84" --retract-length 0.8 --retract-speed 30 --retract-lift 0.4 --no-wipe \
  --center 128,128 --output /tmp/a1_est.gcode "${@:2}" "$1" >/dev/null 2>&1
grep -E "estimated printing time \(normal|^; filament used \[g\]" /tmp/a1_est.gcode

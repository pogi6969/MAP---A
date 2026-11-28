#!/usr/bin/env python3
"""Copy of the UNKNOW ROBOT "Wheel 49 x 30 mm" sumo wheel (aluminium hub, black tyre) as a printed hub +
silicone mold, built exactly like the 32 x 22 copy: N20 motor connection (3 mm D bore 10 deep from the motor side + M3
set screw onto the flat), mold with a D key in the bore and a side pin that keeps the set-screw hole open.
Hub: 36 mm face (like the aluminium face in the photos) = flanges 1.5 thick, 32 mm barrel, tyre 6.5 mm over the face.
Set-screw counterbore goes deep (to 5.5 mm from the centre) so a short M3 x 6 grub screw reaches the shaft."""
import os
import wheel_32x22 as w

w.D, w.W = 49, 30
w.FD, w.BD, w.FT = 36.0, 32.0, 1.5
w.CB_IN, w.DISH = 5.5, 0.0                 # flat face: a dish would fill with silicone when the mold is filled to the brim
w.OUT = os.path.join(w.HERE, 'copy_49x30')
os.makedirs(w.OUT, exist_ok=True)
if __name__ == '__main__':
    w.build('49x30')

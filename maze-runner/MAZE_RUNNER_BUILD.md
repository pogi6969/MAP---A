# Maze Runner: compact SPIKE Prime build (based on WRO2025 SS1 base)

## 1. Base (from the WRO PDF)
- Build **steps 1–60**: hub, 2 large motors, wheels and rear support (the step 60 picture is the finished drive base).
- **Make it smaller:** leave out these parts from steps 1–60:
  - the front purple 3x3 plates and the long black front beam (the low front frame);
  - the side and rear 7L/9L cyan extension beams that stick out past the wheels.
  - Keep: hub, motor mounts, wheels, one rear caster/skid, and the two 7L beams on top of the hub (needed for the sensor mounts).
- **Skip steps 61–158** (forks, racks and arms; not needed in a maze).
- **Result:** about 14 x 13 studs (~11 x 10 cm), 2-wheel drive with a rear skid. It turns on the spot.

## 2. Sensors: 3 x SPIKE Distance (Ultrasonic) Sensor
- **Front:** centred on the front beam, eyes facing forward, 2–3 cm above the floor. Use 2 pins and a 3x5 L-beam on the front motor frame.
- **Left / Right:** one on each side of the hub, facing out at 90°, just above the wheels. Mount each with a 3x5 L-beam pinned to the hub side holes.
  - Keep each sensor face inside the wheel line so it can't catch the walls.

## 3. HuskyLens
- **Mount:** front-top, centred, raised on 2 vertical 7L beams pinned to the top hub beams.
  - Tilt the lens about 15° down so it sees the wall markers and the floor about 10–25 cm ahead.
  - Hold it with 2 M3 screws through its back plate into a 5x7 frame (M3 screws pass through Technic holes).
- **Mode:** Color Recognition or Tag Recognition for maze signs; Line Tracking if the maze has a line.

## 4. Ports and wiring
| Port | Device |
|---|---|
| A | Left drive motor |
| B | Right drive motor |
| C | Front distance sensor |
| D | Left distance sensor |
| E | Right distance sensor |
| F | HuskyLens (UART, through an LPF2 breakout cable/board) |

### HuskyLens to port F
SPIKE does not take the HuskyLens plug directly. You need an **LPF2 breakout** (a cut SPIKE cable or a breakout board) and Pybricks firmware (`UARTDevice`).

| LPF2 pin (port F) | Function | HuskyLens |
|---|---|---|
| 3 | GND | black (−) |
| 4 | 3.3 V | not used |
| 5 | hub TX | blue (R / RX) |
| 6 | hub RX | green (T / TX) |
| 1 / 2 | motor power (battery V) | to a 5 V buck regulator, buck out → red (+) |

- **Power:** port 3.3 V cannot supply the HuskyLens (~0.3 A) reliably. Feed it 5 V from the M1/M2 pins through a small 5 V buck regulator: set the port to full power in code, e.g. `dc(100)`, and keep the GND common.
  - Simpler option: a separate 5 V USB power bank to the HuskyLens USB port, with GND still tied to pin 3.
- **HuskyLens settings:** Protocol Type = **UART 9600**.
- **Cable routing:** route the cables over the top of the hub and clip them to the beams so they don't hang down near the wheels or the left/right sensors.

## 5. Maze logic (wall follower)
- Keep the right wall at about 8 cm using the right sensor.
- Front < 10 cm: turn left 90°.
- Right > 20 cm (opening): turn right 90°, then go forward.
- The HuskyLens colour or tag picks the action at junctions (for example red = stop, green = turn).

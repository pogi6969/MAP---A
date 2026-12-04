# SPIKE Prime FAST WALL AVOIDER + HuskyLens - Pybricks
# Drives straight fast, steers away from close side walls; front wall -> turn to the open side.
# HuskyLens (Color Recognition, Learn Multiple ON): ID1 = BLACK wall, ID2 = obstacle, ID3 = LEFT card,
#   ID4 = RIGHT card, ID5 = GOAL card. General Settings: Protocol = Serial, UART Baudrate = 115200.
#   Camera jobs: black wall ahead -> slow down early (so top speed can be higher), obstacle -> turn,
#   LEFT/RIGHT card -> turn that way at the front wall, GOAL card -> stop.
# Wiring: HuskyLens T -> port F pin 6, R -> pin 5, GND -> pin 3, + from a 5 V converter / power bank.
# No camera / not answering -> runs on ultrasonic only. CENTER button stops it.
from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, UltrasonicSensor
from pybricks.iodevices import UARTDevice
from pybricks.parameters import Port, Direction, Button, Color, Icon
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch

# ---- ports ----
SWAP_SIDES = True            # True = it turned the wrong way (left/right motors swapped). Drives backward? set False
if SWAP_SIDES:
    left_motor = Motor(Port.E, Direction.COUNTERCLOCKWISE)
    right_motor = Motor(Port.B)
else:
    left_motor = Motor(Port.B)
    right_motor = Motor(Port.E, Direction.COUNTERCLOCKWISE)
front = UltrasonicSensor(Port.C)
right = UltrasonicSensor(Port.A)
left = UltrasonicSensor(Port.D)
HUSKY_PORT, BAUD, HUSKY_POWER = Port.F, 115200, 2     # HUSKY_POWER: cable wire feeding the 5 V converter (1/2), 0 = own power
USE_CAMERA = True

# ---- tune ----
WHEEL, AXLE = 56, 112        # mm
SPEED = 900                  # mm/s top speed
MIN_V = 250                  # mm/s slowest while braking
FRONT_STOP = 140             # mm: front wall closer -> turn
SLOW_ZONE = 450              # mm: ultrasonic starts braking here
SIDE_NEAR = 90               # mm: side wall closer -> steer away
OPEN = 250                   # mm: side reading above this = open
K = 2.5                      # deg/s steer per mm too close
MAX_STEER = 150              # deg/s
# camera (picture 320 x 240)
WALL_ID, OBST_ID, LEFT_ID, RIGHT_ID, GOAL_ID = 1, 2, 3, 4, 5
WALL_SLOW_Y = 150            # black wall across the path, bottom edge below this row -> start braking
WALL_STOP_Y = 225            # ... below this row -> wall right ahead (same as FRONT_STOP)
OBST_Y = 200                 # obstacle bottom edge below this row = close -> turn
PATH = (100, 220)            # robot's path columns in the picture
SIGN_W = 40                  # card at least this wide = close enough to obey
CAM_MS = 40                  # camera read period while driving

hub = PrimeHub()
robot = DriveBase(left_motor, right_motor, WHEEL, AXLE)
robot.settings(straight_speed=SPEED, straight_acceleration=3000, turn_rate=600, turn_acceleration=4000)


class HuskyLens:
    HEAD = b"\x55\xaa\x11"

    def __init__(self, port, baud, power_pin=0):
        self.ok = False
        try:
            try:
                self.u = UARTDevice(port, baud, timeout=50, power_pin=power_pin)
            except TypeError:
                self.u = UARTDevice(port, baud, timeout=50)
        except Exception as e:
            print("HuskyLens port error:", e)
            return
        if power_pin:
            wait(2500)                                       # camera boot
        for _ in range(10):
            if self.cmd(0x2C) == 0x2E:                       # knock -> OK
                self.ok = True
                self.cmd(0x2D, bytes([4, 0]))                # Color Recognition
                return
            wait(300)

    def _send(self, c, data=b""):
        f = self.HEAD + bytes([len(data), c]) + data
        self.u.clear()
        self.u.write(f + bytes([sum(f) & 0xFF]))

    def _read(self, n, ms=30):
        buf, t = b"", StopWatch()
        while len(buf) < n and t.time() < ms:
            w = self.u.waiting()
            if w:
                buf += self.u.read(min(w, n - len(buf)))
        return buf

    def _frame(self):
        t, h = StopWatch(), b""
        while t.time() < 60:
            b = self._read(1, 10)
            if not b:
                continue
            h = (h + b)[-3:]
            if h != self.HEAD:
                continue
            lc = self._read(2)
            if len(lc) < 2:
                return None
            n, c = lc[0], lc[1]
            rest = self._read(n + 1)
            if len(rest) < n + 1 or (sum(self.HEAD) + n + c + sum(rest[:-1])) & 0xFF != rest[-1]:
                return None
            return c, rest[:-1]
        return None

    def cmd(self, c, data=b""):
        self._send(c, data)
        r = self._frame()
        return r[0] if r else None

    def blocks(self):
        """[(id, x, y, w, h)] or None"""
        self._send(0x21)
        r = self._frame()
        if not r or r[0] != 0x29 or len(r[1]) < 2:
            return None
        out = []
        for _ in range(r[1][0] | (r[1][1] << 8)):
            f = self._frame()
            if not f or len(f[1]) < 10:
                break
            v = [f[1][i] | (f[1][i + 1] << 8) for i in range(0, 10, 2)]
            out.append((v[4], v[0], v[1], v[2], v[3]))
        return out


class NoCam:
    ok = False


cam = HuskyLens(HUSKY_PORT, BAUD, HUSKY_POWER) if USE_CAMERA else NoCam()
print("HuskyLens", "OK" if cam.ok else "not answering - ultrasonic only")


def look():
    """-> wall_row (bottom row of a black wall across the path, 0 = none), obstacle close, card, goal"""
    b = cam.blocks() if cam.ok else None
    if not b:
        return 0, False, None, False
    wall_row, obst, card, goal = 0, False, None, False
    for i, x, y, w, h in b:
        bottom, inpath = y + h // 2, x - w // 2 < PATH[1] and x + w // 2 > PATH[0]
        if i == WALL_ID and inpath and w >= 120 and w * h >= 300:   # wide black block across the path = wall ahead
            wall_row = max(wall_row, bottom)
        elif i == OBST_ID and inpath and bottom >= OBST_Y:
            obst = True
        elif w >= SIGN_W:
            if i == LEFT_ID:
                card = "L"
            elif i == RIGHT_ID:
                card = "R"
            elif i == GOAL_ID:
                goal = True
    return wall_row, obst, card, goal


def d(s):
    v = s.distance()
    return 2000 if v <= 0 else v


def pick_turn(card):
    robot.stop()
    l, r = d(left), d(right)
    if card == "L" and l >= OPEN:
        robot.turn(-90)
    elif card == "R" and r >= OPEN:
        robot.turn(90)
    elif l < OPEN and r < OPEN:
        robot.turn(180)
    elif r >= l:
        robot.turn(90)
    else:
        robot.turn(-90)


clock = StopWatch()
wall_row, obst, card, goal = 0, False, None, False
hub.light.on(Color.GREEN)
while Button.CENTER not in hub.buttons.pressed():
    if cam.ok and clock.time() >= CAM_MS:
        clock.reset()
        wall_row, obst, card, goal = look()
    if goal:
        robot.stop()
        hub.light.on(Color.BLUE)
        hub.display.icon(Icon.HAPPY)
        break
    f, l, r = d(front), d(left), d(right)
    if f < FRONT_STOP or obst or wall_row >= WALL_STOP_Y:
        pick_turn(card)
        wall_row, obst, card = 0, False, None
        clock.reset()
        continue
    steer = 0
    if l < SIDE_NEAR:
        steer += K * (SIDE_NEAR - l)
    if r < SIDE_NEAR:
        steer -= K * (SIDE_NEAR - r)
    steer = max(-MAX_STEER, min(MAX_STEER, steer))
    # speed: the slower of ultrasonic braking and camera braking (camera sees the wall earlier)
    v = SPEED if f > SLOW_ZONE else MIN_V + (SPEED - MIN_V) * (f - FRONT_STOP) / (SLOW_ZONE - FRONT_STOP)
    if wall_row > WALL_SLOW_Y:
        v = min(v, MIN_V + (SPEED - MIN_V) * (WALL_STOP_Y - wall_row) / (WALL_STOP_Y - WALL_SLOW_Y))
    robot.drive(max(MIN_V, v), steer)
    wait(5)
robot.stop()

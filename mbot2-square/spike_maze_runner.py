# ================================================================
#  MAZE RUNNER - SPIKE Prime (Pybricks)            made with Dracobots Robot Lab
#  Maze 6 rows x 6 columns, start row 4 column 0 facing up, goal: row 2 col 2, row 2 col 3, row 3 col 2, row 3 col 3
#  RUN_MODE 0 = drive the shortest path from your maze picture (walls checked on the way)
#  RUN_MODE 1 = search with flood fill, back to start, then speed run (the map stays in the hub)
#  Ultrasonic sensors: front, left, right. A missing side sensor is replaced by turning and looking.
#  HuskyLens: port F, power cable pin 2 - powered on only, NOT used for walls (ultrasonic only)
#  code.pybricks.com -> paste -> Run. Press Y if Pybricks asks about port power.
#  When it is done: put the robot on the start, RIGHT button = run again, CENTER button = end.
# ================================================================
from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, UltrasonicSensor
from pybricks.parameters import Port, Direction, Button, Color, Axis
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
try:
    from pybricks.iodevices import UARTDevice
except ImportError:
    UARTDevice = None

# ---------------- ports ----------------
LEFT_MOTOR, RIGHT_MOTOR = Port.E, Port.B
FRONT_SONAR = Port.C
LEFT_SONAR = Port.D             # None = no left sensor
RIGHT_SONAR = Port.A            # None = no right sensor
CAMERA_PORT = Port.F            # None = no HuskyLens
CAMERA_POWER = 2         # 2 = hub cable pin 2 (LM2596 board), 1 = pin 1, 0 = own battery

# ---------------- maze (from the app) ----------------
ROWS, COLS = 6, 6
START = (4, 0, 0)   # row, column, heading 0 up 1 right 2 down 3 left (as in the picture)
GOALS = [(2, 2), (2, 3), (3, 2), (3, 3)]
APP_PATH = "EEN"           # N E S W = up right down left in the picture
APP_MAP = [                     # walls per cell, rows from the top: hex digit = N1 + E2 + S4 + W8
    "955113",
    "8156c2",
    "829392",
    "828402",
    "c44506",
    "d55547",
]

# ---------------- settings ----------------
RUN_MODE = 1             # 0 = drive the app path, 1 = flood-fill search
CALIBRATE = False               # True = only print the sensor readings
CELL = 287                 # mm, cell centre to cell centre
WHEEL, AXLE = 56, 110   # wheel diameter, wheel to wheel (mm)
SPEED, TURN_RATE = 450, 450   # mm/s, deg/s (fast gyro turns)
TURN_ACCEL = 3000             # deg/s^2: how hard a turn starts and brakes
STRAIGHT_ACCEL = 2500           # mm/s^2: fast start and braking on straights
TURN_TOL = 0.7                  # deg: a gyro turn ends within this of the exact maze direction
FIX_RATE = 150                  # deg/s: gyro correction after a fast turn
HUB_TOP, HUB_FRONT = Axis.Z, Axis.X   # hub flat, screen up (change if the hub is mounted another way)
WALL_MM = 226            # reading below this = wall next to this cell
FRONT_STOP_MM = 68     # front reading when the robot is in the cell centre
SIDE_MM = 83            # side reading when centred between walls
KP = 1.5                     # deg/s of steering per mm off centre
KH = 2.5                        # deg/s of steering per degree off the gyro heading (drives dead straight)
TOO_CLOSE = 25                  # mm closer than centred = about to scrape a side wall
AVOID = 3.0                     # deg/s extra steering per mm inside TOO_CLOSE (pushes off the wall)
MAX_STEER = 90                  # deg/s
V_MIN = 120                     # mm/s at the end of the braking curve
USE_CAMERA_WALLS = False        # False = walls from the ultrasonic sensors only (HuskyLens stays powered on)
WALL_ID = 1                     # HuskyLens Color Recognition: learn ONLY ID 1 = the wall colour (no other IDs)
WALL_H = 60                     # wall-colour block this tall (px) across the middle = wall at the end of this cell

hub = PrimeHub(top_side=HUB_TOP, front_side=HUB_FRONT)
hub.light.on(Color.ORANGE)                      # keep the robot still: the gyro calibrates
clock = StopWatch()
try:
    while not hub.imu.ready() and clock.time() < 3000:
        wait(10)
except AttributeError:
    wait(1000)
hub.imu.reset_heading(0)
robot = DriveBase(Motor(LEFT_MOTOR, Direction.COUNTERCLOCKWISE), Motor(RIGHT_MOTOR), WHEEL, AXLE)
try:
    robot.settings(straight_speed=SPEED, straight_acceleration=STRAIGHT_ACCEL, turn_rate=TURN_RATE, turn_acceleration=TURN_ACCEL)
except ValueError:                              # faster than the motors can go: use their limit
    robot.settings(straight_speed=min(SPEED, 400), straight_acceleration=2000, turn_rate=400, turn_acceleration=2500)
try:
    robot.use_gyro(True)                        # DriveBase turns and drives straight by the gyro
except AttributeError:
    pass                                        # older firmware: gyro_turn still corrects with hub.imu
front = UltrasonicSensor(FRONT_SONAR)
lsonar = UltrasonicSensor(LEFT_SONAR) if LEFT_SONAR else None
rsonar = UltrasonicSensor(RIGHT_SONAR) if RIGHT_SONAR else None


class HuskyLens:
    HEAD = b"\x55\xaa\x11"
    BAUDS = (115200, 9600, 1000000)                            # every HuskyLens "UART Baudrate" setting

    def __init__(self, port, baud, power_pin=0):
        self.ok, self.baud = False, None
        try:
            self.uart = self._open(port, baud, power_pin)
        except Exception as e:
            print("HuskyLens port error:", e)
            return
        if power_pin:
            print("power on pin", power_pin, "- HuskyLens screen should light up")
            wait(2500)                                         # camera boots after the power comes on
        order = [baud] + [b for b in self.BAUDS if b != baud]
        for _ in range(6):                                     # camera needs about 3 s to start up
            for b in order:
                try:
                    self.uart.set_baudrate(b)
                except AttributeError:
                    self.uart = self._open(port, b, power_pin)
                if self.cmd(0x2C) == 0x2E:                     # knock -> OK
                    self.ok, self.baud = True, b
                    return
            wait(400)

    def _open(self, port, b, power_pin):
        try:
            return UARTDevice(port, b, timeout=50, power_pin=power_pin)    # Pybricks v4: power on pin 1 / 2
        except TypeError:
            if power_pin:
                print("this Pybricks has no power_pin - update it to v4 so the hub can power the camera")
            return UARTDevice(port, b, timeout=50)

    def _send(self, cmd, data=b""):
        f = self.HEAD + bytes([len(data), cmd]) + data
        self.uart.clear()
        self.uart.write(f + bytes([sum(f) & 0xFF]))

    def _read(self, n, ms=40):
        buf, t = b"", StopWatch()
        while len(buf) < n and t.time() < ms:
            w = self.uart.waiting()
            if w:
                buf += self.uart.read(min(w, n - len(buf)))
            else:
                wait(1)
        return buf

    def _frame(self):
        t, h = StopWatch(), b""
        while t.time() < 80:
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

    def color_mode(self):
        return self.cmd(0x2D, bytes([4, 0])) == 0x2E              # 4 = Color Recognition

    def blocks(self):
        """[(id, x, y, w, h)] centre x / y and size in pixels, None = no answer"""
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


class NoCamera:
    ok = False


cam = NoCamera()
if CAMERA_PORT and UARTDevice:
    cam = HuskyLens(CAMERA_PORT, 9600, CAMERA_POWER)
    print("HuskyLens", "OK at %d baud" % cam.baud if cam.ok else "not answering - running without it")
    if cam.ok and USE_CAMERA_WALLS:
        cam.color_mode()

DR, DC = (-1, 0, 1, 0), (0, 1, 0, -1)
walls = [[0] * COLS for _ in range(ROWS)]   # bit 0 N, 1 E, 2 S, 3 W
seen = [[False] * COLS for _ in range(ROWS)]
dist = [[0] * COLS for _ in range(ROWS)]
goals = list(GOALS)
r, c, h = START


def inside(rr, cc):
    return 0 <= rr < ROWS and 0 <= cc < COLS


def add_wall(rr, cc, d):
    walls[rr][cc] |= 1 << d
    nr, nc = rr + DR[d], cc + DC[d]
    if inside(nr, nc):
        walls[nr][nc] |= 1 << ((d + 2) % 4)


def remove_wall(rr, cc, d):
    nr, nc = rr + DR[d], cc + DC[d]
    if not inside(nr, nc):
        return                                  # outer walls always stay
    walls[rr][cc] &= ~(1 << d)
    walls[nr][nc] &= ~(1 << ((d + 2) % 4))


def read(s):
    v = [s.distance() for _ in range(3)]
    v.sort()
    return v[1]


def look(right_side):
    """no sensor on that side: gyro turn, read the front sensor, gyro turn back"""
    gyro_turn(maze_heading() + (90 if right_side else -90))
    d = read(front)
    gyro_turn(maze_heading())
    return d


def forward_cells(n):
    """n cells in one go, no stop in between: centred between the side walls, gyro holds the heading,
    pushes off a side wall that is too close, brakes v = sqrt(2*a*d) onto the last cell centre or onto
    a wall ahead. Returns the cells driven (0 = blocked, did not move)."""
    if read(front) < FRONT_STOP_MM + 20:
        return 0
    target = n * CELL
    robot.reset()
    near = SIDE_MM - TOO_CLOSE
    while True:
        s = robot.distance()
        f = front.distance()
        to_go = target - s
        if 0 < f < 2000:                        # wall ahead: stop on it exactly
            to_go = min(to_go, f - FRONT_STOP_MM)
        if to_go <= 3:
            break
        lv = lsonar.distance() if lsonar else 2000
        rv = rsonar.distance() if rsonar else 2000
        lv, rv = lv if lv > 0 else 2000, rv if rv > 0 else 2000
        e = 0
        if lv < WALL_MM and rv < WALL_MM:
            e = (rv - lv) / 2
        elif lv < WALL_MM:
            e = SIDE_MM - lv
        elif rv < WALL_MM:
            e = rv - SIDE_MM
        push = (AVOID * (near - lv) if lv < near else 0) - (AVOID * (near - rv) if rv < near else 0)
        steer = KP * e - KH * heading_error() + push
        v = max(V_MIN, min(SPEED, (2 * STRAIGHT_ACCEL * to_go) ** 0.5 * 0.8))
        if push:
            v = min(v, SPEED * 0.6)             # slow down while pushing off a wall
        robot.drive(v, max(-MAX_STEER, min(MAX_STEER, steer)))
        wait(5)
    robot.stop()
    f = read(front)
    if f < WALL_MM:                             # wall ahead: exact distance from it
        robot.straight(f - FRONT_STOP_MM)
    return min(n, int((robot.distance() + CELL / 2) // CELL))


def forward_cell():
    """one cell. False = blocked, did not move"""
    return forward_cells(1) == 1


def run_length(d):
    """cells the shortest path goes straight on in direction d (the speed run drives them in one go)"""
    rr, cc, n = r, c, 0
    while not walls[rr][cc] & (1 << d) and (rr, cc) not in goals:
        nr, nc = rr + DR[d], cc + DC[d]
        if not inside(nr, nc) or dist[nr][nc] != dist[rr][cc] - 1:
            break
        rr, cc, n = nr, nc, n + 1
    return max(1, n)


def wrap(a):
    a %= 360
    return a - 360 if a > 180 else a


def maze_heading():
    """gyro heading (deg) of the current maze direction h"""
    return (h - START[2]) * 90


def heading_error():
    """gyro: how far the robot points away from its maze direction (degrees)"""
    return wrap(hub.imu.heading() - maze_heading())


def gyro_turn(target):
    """fast turn to an exact gyro heading: one quick turn (accelerate, full rate, brake), then the gyro
    checks the angle and fixes what is left (wheel slip, overshoot). Also removes drift from driving."""
    e = wrap(target - hub.imu.heading())
    if abs(e) > TURN_TOL:
        robot.turn(e)
    for _ in range(3):
        e = wrap(target - hub.imu.heading())
        if abs(e) <= TURN_TOL:
            break
        robot.settings(turn_rate=FIX_RATE)
        robot.turn(e)
        robot.settings(turn_rate=TURN_RATE)


def turn_to(d):
    """turns to maze direction d with the gyro"""
    global h
    h = d
    gyro_turn(maze_heading())


def outer_walls():
    for rr in range(ROWS):
        for cc in range(COLS):
            walls[rr][cc] = 0
            seen[rr][cc] = False
    for i in range(COLS):
        add_wall(0, i, 0)
        add_wall(ROWS - 1, i, 2)
    for i in range(ROWS):
        add_wall(i, 0, 3)
        add_wall(i, COLS - 1, 1)


def load_app_map():
    for rr in range(ROWS):
        for cc in range(COLS):
            walls[rr][cc] = int(APP_MAP[rr][cc], 16)
            seen[rr][cc] = True


def flood(to_start, known_only):
    for rr in range(ROWS):
        for cc in range(COLS):
            dist[rr][cc] = 9999
    q = [(START[0], START[1])] if to_start else list(goals)
    for (rr, cc) in q:
        dist[rr][cc] = 0
    i = 0
    while i < len(q):
        rr, cc = q[i]
        i += 1
        for d in range(4):
            if walls[rr][cc] & (1 << d):
                continue
            nr, nc = rr + DR[d], cc + DC[d]
            if not inside(nr, nc) or (known_only and not seen[nr][nc]):
                continue
            if dist[nr][nc] > dist[rr][cc] + 1:
                dist[nr][nc] = dist[rr][cc] + 1
                q.append((nr, nc))


def best_dir():
    """straight, right, left, back: the first way that goes downhill"""
    best, bd = -1, 9999
    for k in (0, 1, 3, 2):
        d = (h + k) % 4
        if walls[r][c] & (1 << d):
            continue
        nr, nc = r + DR[d], c + DC[d]
        if inside(nr, nc) and dist[nr][nc] < bd:
            best, bd = d, dist[nr][nc]
    return best


def camera_check():
    if not USE_CAMERA_WALLS or not cam.ok:
        return
    b = cam.blocks()
    for (i, x, y, w, hh) in (b or []):
        if i == WALL_ID and hh >= WALL_H and abs(x - 160) < w / 2:
            add_wall(r, c, h)                   # wall colour across the picture centre: wall ahead


def sense():
    f = read(front)
    lv = read(lsonar) if lsonar else look(False)
    rv = read(rsonar) if rsonar else look(True)
    dl, dr = (h + 3) % 4, (h + 1) % 4
    for v, d in ((lv, dl), (f, h), (rv, dr)):
        if v < WALL_MM:
            add_wall(r, c, d)
        elif v > WALL_MM + 40:
            remove_wall(r, c, d)
    camera_check()
    seen[r][c] = True


def explore(to_start):
    """map while driving; never gives up"""
    global r, c
    steps = 0
    while True:
        sense()
        if to_start:
            arrived = r == START[0] and c == START[1]
        else:
            arrived = (r, c) in goals
        if arrived:
            return
        flood(to_start, False)
        d = best_dir() if dist[r][c] < 9999 else -1
        if d < 0:
            outer_walls()
            sense()
            flood(to_start, False)
            d = best_dir()
            if d < 0:
                d = (h + 2) % 4
        turn_to(d)
        if forward_cell():
            r, c = r + DR[h], c + DC[h]
        else:
            add_wall(r, c, h)
        steps += 1
        if steps > ROWS * COLS * 6:
            outer_walls()
            steps = 0


def speed_run():
    global r, c
    flood(False, True)
    if dist[r][c] >= 9999:
        flood(False, False)
    for _ in range(ROWS * COLS * 2):
        if (r, c) in goals:
            return
        d = best_dir()
        if d < 0:
            return
        turn_to(d)
        n = run_length(d)
        k = forward_cells(n)                    # straight cells joined: no stop in between
        r, c = r + DR[h] * k, c + DC[h] * k
        if k < n:                               # unexpected wall
            add_wall(r, c, h)
            flood(False, False)


def save_map():
    data = [77, 82, ROWS, COLS]
    for rr in range(ROWS):
        for cc in range(COLS):
            data.append(walls[rr][cc] | (16 if seen[rr][cc] else 0))
    try:
        hub.system.storage(0, write=bytes(data))
    except Exception:
        pass


def load_map():
    try:
        d = hub.system.storage(0, read=4 + ROWS * COLS)
    except Exception:
        return False
    if d[0] != 77 or d[1] != 82 or d[2] != ROWS or d[3] != COLS:
        return False
    for rr in range(ROWS):
        for cc in range(COLS):
            v = d[4 + rr * COLS + cc]
            walls[rr][cc], seen[rr][cc] = v & 15, bool(v & 16)
    return True


def main():
    global r, c, h
    r, c, h = START
    hub.imu.reset_heading(0)                    # robot is on the start: gyro heading 0 = START direction
    outer_walls()
    hub.light.on(Color.CYAN)
    if RUN_MODE == 0:                           # drive the path from the picture
        load_app_map()
        i = 0
        while i < len(APP_PATH):
            ch, n = APP_PATH[i], 1
            while i + n < len(APP_PATH) and APP_PATH[i + n] == ch:
                n += 1                          # same direction: one run, no stop in between
            turn_to("NESW".index(ch))
            k = forward_cells(n)
            r, c = r + DR[h] * k, c + DC[h] * k
            if k < n:                           # unexpected wall: search from here
                hub.speaker.beep(300, 300)
                explore(False)
                break
            i += n
    else:                                       # search, return, speed run
        if not load_map():
            explore(False)
            save_map()
            hub.speaker.beep(900, 150)
            explore(True)
            turn_to(START[2])
            save_map()
            wait(1500)
        speed_run()
    robot.stop()
    hub.light.on(Color.GREEN)
    for f in (900, 900, 1300):
        hub.speaker.beep(f, 120)
        wait(60)
    print("done at row", r, "column", c)


if CALIBRATE:
    while True:
        print("front", front.distance(), "left", lsonar.distance() if lsonar else "-", "right", rsonar.distance() if rsonar else "-")
        wait(300)

while True:                                     # never ends by itself: CENTER button ends it
    main()
    print("put the robot on the start and press RIGHT to run again. CENTER ends it.")
    while Button.RIGHT not in hub.buttons.pressed():
        wait(20)
    while Button.RIGHT in hub.buttons.pressed():
        wait(20)
    wait(500)

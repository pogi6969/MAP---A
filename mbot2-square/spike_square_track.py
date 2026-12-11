# SPIKE Prime (Pybricks) - square track: drive straight on the gyro, front ultrasonic sees a wall -> exact 90 deg RIGHT turn, repeat forever.
#   Left / right ultrasonic sensors: a side wall that gets too close is avoided (aims away, then the gyro straightens again).
#   LEFT button = start the square loop     RIGHT button = stop (while running) / turn test (while idle)
#   Gyro: straights hold the heading, turns go to absolute headings (90, 180, 270, 360 ...) so errors never add up.
#   No jitter: the straights use ONE gyro controller that drives the two wheels directly (the DriveBase gyro
#   controller is used only for the turns, so two controllers never fight), no deadband, no steering lag.
from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, UltrasonicSensor
from pybricks.parameters import Port, Direction, Button, Color, Stop
from pybricks.robotics import DriveBase
from pybricks.tools import wait, StopWatch
try:
    from pybricks.iodevices import UARTDevice
except ImportError:
    UARTDevice = None

# ---------------- settings ----------------
LEFT_MOTOR, RIGHT_MOTOR = Port.E, Port.B
FRONT_SONAR = Port.C
LEFT_SONAR = Port.D           # None = no left sensor
RIGHT_SONAR = Port.A          # None = no right sensor
CAMERA_PORT = Port.F          # HuskyLens: powered on only, not used. None = off
CAMERA_POWER = 2              # hub cable pin 2 powers the camera (1 = pin 1)
WHEEL, AXLE = 56, 112        # wheel diameter, wheel to wheel (mm)
MOVE_SPEED = 0               # mm/s on the straights. 0 = the motors' maximum speed
APPROACH_SPEED = 320         # mm/s just before the wall
BRAKE_ACCEL = 2500           # mm/s^2: full speed until the last moment, then brakes this hard for the wall
BRAKE_LAG_MM = 60            # extra braking room for the sensor delay
TURN_RATE = 0                # deg/s turning speed. 0 = as fast as the motors go
TURN_ACCEL = 8000            # deg/s^2
STOP_MM = 70                 # stop and turn at this front distance (7 cm)
STOP_HITS = 2                # readings in a row below STOP_MM before it turns (ignores noise)
KP_STRAIGHT = 5.0            # deg/s of steering per degree off the heading
KD_STRAIGHT = 0.08           # damping: steering against the turning speed (stops wobble)
MAX_STEER = 120              # deg/s
SIDE_SMOOTH = 0.4            # 0..1 side sensor smoothing
SIDE_MIN_MM = 50             # side wall closer than 5 cm -> aim away
AVOID = 0.4                  # degrees of heading away from the wall per mm inside SIDE_MIN_MM
MAX_AVOID_DEG = 8            # never angle more than this away from the straight line
AVOID_RATE = 0.4             # deg per loop: the avoid angle changes gently (no jerk)
AVOID_SPEED = 0.7            # drive at this part of the speed while aiming away from a side wall
TURN_TOL = 1.0               # deg: the turn is done within this of the target
FIX_RATE = 250               # deg/s for the final gyro correction
SETTLE_MS = 0                # no pause before / after a turn
TURNS_PER_LAP = 4
HEADROOM = 0.95              # wheels never asked for more than 95% of the motor top speed: steering always works

hub = PrimeHub()
left = Motor(LEFT_MOTOR, Direction.COUNTERCLOCKWISE)
right = Motor(RIGHT_MOTOR)
robot = DriveBase(left, right, WHEEL, AXLE)
MOTOR_MAX = min(left.control.limits()[0], right.control.limits()[0])     # deg/s
MM_TO_DEG = 360 / (3.14159 * WHEEL)                                       # wheel mm/s -> motor deg/s
TURN_TO_MM = 3.14159 * AXLE / 360                                         # robot deg/s -> wheel mm/s difference
if not MOVE_SPEED:                                # full motor speed: max deg/s of the motor -> mm/s of the wheel
    MOVE_SPEED = int(MOTOR_MAX / MM_TO_DEG)
if not TURN_RATE:                                 # fastest turn: both wheels at full speed, opposite ways
    TURN_RATE = int(MOVE_SPEED * 360 / (3.14159 * AXLE))
print("forward speed", MOVE_SPEED, "mm/s  turn rate", TURN_RATE, "deg/s")
try:
    robot.settings(straight_speed=MOVE_SPEED, turn_rate=TURN_RATE, turn_acceleration=TURN_ACCEL)
except ValueError:                                # faster than the motors allow: use their limit
    MOVE_SPEED, TURN_RATE = int(MOVE_SPEED * 0.9), int(TURN_RATE * 0.9)
    robot.settings(straight_speed=MOVE_SPEED, turn_rate=TURN_RATE, turn_acceleration=TURN_ACCEL)
try:
    robot.use_gyro(True)                          # gyro turns
except AttributeError:
    pass
try:
    robot.heading_control.target_tolerances(position=TURN_TOL)   # a turn is done within TURN_TOL: no slow creep / hunting at the end
except Exception:
    pass
front = UltrasonicSensor(FRONT_SONAR)
camera = None
if CAMERA_PORT and UARTDevice:                    # HuskyLens on: power only, no functions
    try:
        camera = UARTDevice(CAMERA_PORT, 9600, power_pin=CAMERA_POWER)
    except Exception as e:
        print("HuskyLens power:", e)
lsonar = UltrasonicSensor(LEFT_SONAR) if LEFT_SONAR else None
rsonar = UltrasonicSensor(RIGHT_SONAR) if RIGHT_SONAR else None


def front_mm():
    v = []
    for _ in range(3):
        d = front.distance()
        v.append(2000 if d <= 0 else d)          # no echo = nothing in front
    v.sort()
    return v[1]                                  # median of 3


def side_mm(s, last=2000):
    """side distance; a missing echo keeps the last value (a wall too close drops out -> no jerk to 2000)"""
    if s is None:
        return 2000
    d = s.distance()
    return last if d <= 0 else min(d, 400)


def stop(ms=SETTLE_MS):
    robot.stop()
    left.brake()
    right.brake()
    wait(ms)


def wheels(speed, steer):
    """speed mm/s forward, steer deg/s (+ = right). Never asks a motor for more than it can do:
    at full speed both wheels are scaled down together, so the steering stays exact."""
    diff = steer * TURN_TO_MM
    l, r = (speed + diff) * MM_TO_DEG, (speed - diff) * MM_TO_DEG
    m, top = max(abs(l), abs(r)), MOTOR_MAX * HEADROOM
    if m > top:
        l, r = l * top / m, r * top / m
    left.run(l)
    right.run(r)


def turn_to(target):
    """fast gyro turn to an absolute heading, then the gyro fixes what is left. No pauses; ends with BRAKE
    (not HOLD), so the wheels never hunt back and forth after the turn."""
    e = target - hub.imu.heading()
    if abs(e) > TURN_TOL:
        robot.turn(e, then=Stop.BRAKE)
    for _ in range(4):                            # robot.turn() already ends standing still: no waiting
        e = target - hub.imu.heading()
        if abs(e) <= TURN_TOL:
            break
        robot.settings(turn_rate=FIX_RATE)
        robot.turn(e, then=Stop.BRAKE)
        robot.settings(turn_rate=TURN_RATE)
    stop()


def drive_to_wall(target):
    """straight on the gyro heading until the wall is at STOP_MM. False = RIGHT button pressed."""
    robot.stop()                                  # the wheels are driven directly on the straights
    hits = 0
    ls, rs = side_mm(lsonar), side_mm(rsonar)
    push = 0
    clock = StopWatch()
    last_err, last_t, derr = target - hub.imu.heading(), 0, 0
    while True:
        if Button.RIGHT in hub.buttons.pressed():
            stop(0)
            return False
        d = front_mm()
        if d <= STOP_MM:
            hits += 1
            if hits >= STOP_HITS:
                stop()
                return True
        else:
            hits = 0
        ls += SIDE_SMOOTH * (side_mm(lsonar, ls) - ls)    # smoothed side distances (one bad echo does not jerk it)
        rs += SIDE_SMOOTH * (side_mm(rsonar, rs) - rs)
        want = 0                                  # side wall too close: aim a few degrees away from it
        if ls < SIDE_MIN_MM:                      # left wall -> aim right
            want += AVOID * (SIDE_MIN_MM - ls)
        if rs < SIDE_MIN_MM:                      # right wall -> aim left
            want -= AVOID * (SIDE_MIN_MM - rs)
        want = max(-MAX_AVOID_DEG, min(MAX_AVOID_DEG, want))
        push += max(-AVOID_RATE, min(AVOID_RATE, want - push))   # avoid angle changes gently
        err = target + push - hub.imu.heading()   # + = pointing left of the line -> steer right
        t = clock.time()
        dt = max(1, t - last_t) / 1000
        derr += 0.3 * ((err - last_err) / dt - derr)   # deg/s, filtered: no derivative noise = no jitter
        last_err, last_t = err, t
        steer = max(-MAX_STEER, min(MAX_STEER, KP_STRAIGHT * err + KD_STRAIGHT * derr))
        room = max(0, d - STOP_MM - BRAKE_LAG_MM)  # braking curve: full speed until the last moment
        speed = min(MOVE_SPEED, (APPROACH_SPEED ** 2 + 2 * BRAKE_ACCEL * room) ** 0.5)
        speed *= 1 - (1 - AVOID_SPEED) * abs(push) / MAX_AVOID_DEG    # eases off smoothly near a side wall
        wheels(speed, steer)
        wait(3)


def wait_release():
    while hub.buttons.pressed():
        wait(20)
    wait(100)


def gyro_ready():
    hub.light.on(Color.ORANGE)                    # keep still: the gyro calibrates
    t = StopWatch()
    try:
        while not hub.imu.ready() and t.time() < 3000:
            wait(10)
    except AttributeError:
        wait(1000)
    wait(300)
    hub.imu.reset_heading(0)


def run_square():
    gyro_ready()
    hub.light.on(Color.GREEN)
    turns = 0
    while True:
        if not drive_to_wall(turns * 90):
            break
        turns += 1
        turn_to(turns * 90)                       # exact right turn to the next side
        print("lap", turns // TURNS_PER_LAP, "turn", turns % TURNS_PER_LAP, "err", round(turns * 90 - hub.imu.heading(), 1))
        if Button.RIGHT in hub.buttons.pressed():
            break
    stop(50)
    hub.light.on(Color.BLUE)
    wait_release()


def turn_test():
    gyro_ready()
    turn_to(90)
    print("90 ->", round(hub.imu.heading(), 1))
    hub.light.on(Color.BLUE)


hub.light.on(Color.BLUE)
print("LEFT: run square   RIGHT: turn test")
while True:
    pressed = hub.buttons.pressed()
    if Button.LEFT in pressed:
        wait_release()
        run_square()
    elif Button.RIGHT in pressed:
        wait_release()
        turn_test()
    wait(40)

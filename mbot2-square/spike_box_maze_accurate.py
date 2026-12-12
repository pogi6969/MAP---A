# SPIKE Prime (Pybricks) - BOX MAZE ACCURATE (fast + accurate version of spike_square_track.py)
#   Extra accuracy: stays centred in the 20 cm corridor (left/right walls), gyro integral removes the slow pull of
#   unequal wheels (exactly straight), arc start averaged over the front readings, walls correct gyro drift.
#   Faster straights: speed limit unlocked up to 1.5x, live top speed starts at 100% and is remembered between runs,
#   no slowdown for centring (only when a wall is really too close), BOOST = full battery power on the straights
#   from 40 ms after each arc right up to the next arc.
#   Faster arcs: bigger arc radius (shorter path), outer wheel at the live top speed, no braking before the arc
#   (only the inner wheel slows), arc starts at the exact odometry point (no sensor delay), quick wheels,
#   ARC_BOOST = outer wheel at full power, inner wheel slaved to it for the exact radius, exit from the real turn rate.
# Square track / box maze (20 x 20 cm corridors): drive straight on the gyro, and at each
#   corner turn RIGHT in one smooth arc WITHOUT stopping (the turn is blended into the drive), repeat forever.
#   The front ultrasonic starts the arc, the gyro steers the arc to the exact next heading (90, 180, 270, 360 ...),
#   so errors never add up. Left / right ultrasonic: a side wall that gets too close is avoided.
#   LEFT button = start     RIGHT button = stop (while running) / turn test (while idle)
#   No jitter: ONE gyro controller drives the two wheels directly, no noisy derivative, side sensor dropouts
#   ignored, steering headroom at full speed.
from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, UltrasonicSensor
from pybricks.parameters import Port, Direction, Button, Color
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
WHEEL, AXLE = 62.4, 112       # wheel diameter, wheel to wheel (mm)
CELL = 200                    # maze corridor width (mm): 20 x 20 cm
MOVE_SPEED = 0                # mm/s on the straights. 0 = the motors' maximum speed
BRAKE_ACCEL = 15000            # mm/s^2: full speed until the last moment, then brakes to the arc speed
BRAKE_LAG_MM = 20             # 60 extra braking room for the sensor delay
STOP_MM = 90                 # front reading where your old stop-and-turn happened (the corner point)
ARC_R = CELL / 2 + 30         # arc radius (mm): bigger = faster corner, passes nearer the inside corner. CELL / 2 = safest
ENTRY_EARLY_MM = 5            # arc starts this much early: the wheels need a moment to reach the arc speeds
ARC_START_MM = STOP_MM + ARC_R + ENTRY_EARLY_MM   # front reading where the arc starts (move it if the arc ends off centre)
LOOK_MM = 60                  # front readings this far before the arc start plan the exact start point
PRE_BRAKE = False             # False = no braking before the arc: inner wheel slows, outer keeps full speed (fastest)
ARC_SPEED = 0                 # mm/s through the arc. 0 = fastest the outer wheel allows
KP_ARC = 6.0                  # deg/s of steering per degree behind / ahead of the arc
ARC_END_TOL = 0               # deg: the arc hands over to the straight this close to the new heading. 0 = auto
                              #   (exactly where the wheels can stop the turning on the new heading: no overshoot)
MOTOR_ACCEL = 15000           # deg/s^2 wheel acceleration: fast = the arc starts and ends on time (default is slow)
MOTOR_LAG_S = 0.025           # s the motors need to follow a new speed (sets the auto ARC_END_TOL)
EMERGENCY_MM = 45             # front closer than this = safe stop and point turn
TURN_RATE = 0                 # deg/s point turn (only for the emergency turn / turn test). 0 = max
TURN_ACCEL = 8000             #8000 deg/s^2
STOP_HITS = 2                 # readings in a row below ARC_START_MM before the arc starts (ignores noise)
KP_STRAIGHT = 5.0             # deg/s of steering per degree off the heading
MAX_STEER = 80                #80 deg/s of correction (on top of the arc's own turning)
SIDE_SMOOTH = 0.3             # 0..1 side sensor smoothing
SIDE_MIN_MM = 60              # side wall closer than 6 cm -> aim away
AVOID = 0.4                   # degrees of heading away from the wall per mm inside SIDE_MIN_MM
MAX_AVOID_DEG = 5             # never angle more than this away from the straight line
AVOID_RATE = 0.2              # 0.4 deg per loop: the avoid angle changes gently (no jerk)
AVOID_SPEED = 0.9             # 0.7 drive at this part of the speed while aiming away from a side wall
TURN_TOL = 1.0                # deg: point turn done within this of the target
FIX_RATE = 200                # deg/s for the point turn's final gyro correction
SETTLE_MS = 2                # stand still before and after a point turn
TURNS_PER_LAP = 4
WALL_SEEN_MM = 150            # side reading below this = a wall is there
CENTER_GAIN = 0.12            # deg of heading per mm off the corridor centre (gentle, no wobble)
KI_STRAIGHT = 1.5             # deg/s per deg*s: removes a constant pull (wheel size difference) = exactly straight
MAX_I = 20                    # deg/s the integral may add
I_ZONE = 2.0                  # deg: only integrate when this close to the heading (not right after an arc)
HEADROOM = 0.95               # wheels never asked for more than 95% of the motor top speed: steering always works
SPEED_LIMIT = 1.5             # straights: unlock up to this x the motors' default top speed (if the hub allows it)
BOOST = True                  # straights: past the motor speed limit = full battery power once cruising; the wheels
                              #   are kept equal by their measured speeds + the gyro. False = speed-limited only
ARC_BOOST = True              # arcs: outer wheel full battery power, inner wheel holds the exact radius (faster arc)
BOOST_FROM = 90               # % power the boost starts at, rising to 100 % in 0.15 s (smooth, no jerk)
BOOST_END_MM = 0              # boost right up to the arc (the arc boost takes over seamlessly)
BOOST_AFTER_MS = 40           # boost starts this soon after the heading has settled (after an arc)
BOOST_RAMP_MS = 60            # ms from BOOST_FROM to 100 % power
BAL_P = 0.1                   # % power per deg/s the wheels differ from what the gyro wants
BAL_I = 2.0                   # % power per deg/s*s: learns the motor difference (kept between straights)
TRIM_RATE = 0.3               # 1/s: walls slowly correct gyro drift (heading trim) = straight along the walls every lap
MAX_TRIM = 6                  # deg
CRUISE_MS = 120               # ms at full speed before the straight top speed is measured (skips the speed-up)
#   Straights: they start at HEADROOM and the top speed is raised LIVE to the fastest speed the motors really hold
#   (measured), never more: a maxed-out motor can't steer = jitter. Arcs keep HEADROOM (unchanged).

hub = PrimeHub()
left = Motor(LEFT_MOTOR, Direction.COUNTERCLOCKWISE)
right = Motor(RIGHT_MOTOR)
robot = DriveBase(left, right, WHEEL, AXLE)
for m in (left, right):                           # quick wheel response for the blended arc
    for a in (MOTOR_ACCEL, 10000, 8000, 5000):
        try:
            m.control.limits(acceleration=a)
            break
        except Exception:
            pass
MOTOR_MAX = min(left.control.limits()[0], right.control.limits()[0])     # deg/s
MM_TO_DEG = 360 / (3.14159 * WHEEL)                                       # wheel mm/s -> motor deg/s
TURN_TO_MM = 3.14159 * AXLE / 360                                         # robot deg/s -> wheel mm/s difference
ARC_RATIO = (2 * ARC_R - AXLE) / (2 * ARC_R + AXLE)                     # inner / outer wheel speed on the arc
ARC_LEN = 3.14159 * ARC_R / 2                                             # mm driven through a 90 deg arc
if not MOVE_SPEED:                                # full motor speed: max deg/s of the motor -> mm/s of the wheel
    MOVE_SPEED = int(MOTOR_MAX / MM_TO_DEG)
ARC_AUTO, END_AUTO = not ARC_SPEED, not ARC_END_TOL
if not ARC_SPEED:                                 # outer wheel of the arc at the top speed
    ARC_SPEED = int(HEADROOM * MOVE_SPEED / (1 + AXLE / 2 / ARC_R))
ACC_MM = min(left.control.limits()[1], right.control.limits()[1]) / MM_TO_DEG   # wheel accel mm/s^2
BRAKE_ACCEL = min(BRAKE_ACCEL, 0.9 * ACC_MM)      # never plan to brake harder than the wheels can: arc speed on time
ARC_RATE = ARC_SPEED / ARC_R * 57.2958            # deg/s the robot turns in the arc
if not ARC_END_TOL:                               # turning stops exactly on the new heading
    ARC_END_TOL = ARC_RATE ** 2 / (2 * ACC_MM / TURN_TO_MM) + ARC_RATE * MOTOR_LAG_S
if not TURN_RATE:
    TURN_RATE = int(MOVE_SPEED * 360 / (3.14159 * AXLE))
print("straight", MOVE_SPEED, "mm/s  arc", ARC_SPEED, "mm/s  radius", ARC_R, "mm  exit", round(ARC_END_TOL, 1), "deg")
try:
    robot.settings(straight_speed=MOVE_SPEED, turn_rate=TURN_RATE, turn_acceleration=TURN_ACCEL)
except ValueError:
    TURN_RATE = int(TURN_RATE * 0.9)
    robot.settings(turn_rate=TURN_RATE, turn_acceleration=TURN_ACCEL)
try:
    robot.use_gyro(True)                          # gyro point turns
except AttributeError:
    pass
front = UltrasonicSensor(FRONT_SONAR)
camera = None
if CAMERA_PORT and UARTDevice:                    # HuskyLens on: power only, no functions
    try:
        camera = UARTDevice(CAMERA_PORT, 9600, power_pin=CAMERA_POWER)
    except Exception as e:
        print("HuskyLens power:", e)
for m in (left, right):                           # higher top speed for the straights only
    for f in (SPEED_LIMIT, 1.3, 1.2, 1.1, 1.05):
        try:
            m.control.limits(speed=int(MOTOR_MAX * f))
            break
        except Exception:
            pass
STRAIGHT_MAX = max(MOTOR_MAX, min(left.control.limits()[0], right.control.limits()[0]))  # deg/s
FAST_SPEED = STRAIGHT_MAX / MM_TO_DEG             # mm/s asked for on the straights (capped live by the real top)
ARC_TOP = MOTOR_MAX * HEADROOM                    # arcs: same as before
print("straight top up to", int(FAST_SPEED), "mm/s")
lsonar = UltrasonicSensor(LEFT_SONAR) if LEFT_SONAR else None
rsonar = UltrasonicSensor(RIGHT_SONAR) if RIGHT_SONAR else None


def front_mm():
    d = front.distance()
    return 2000 if d <= 0 else d                  # no echo = nothing in front


def side_mm(s, last=2000):
    """side distance; a missing echo keeps the last value (a wall too close drops out -> no jerk to 2000)"""
    if s is None:
        return 2000
    d = s.distance()
    return last if d <= 0 else min(d, 400)


def odo():
    """mm driven (average of both wheels)"""
    return (left.angle() + right.angle()) / 2 / MM_TO_DEG


def stop(ms=SETTLE_MS):
    robot.stop()
    left.brake()
    right.brake()
    wait(ms)


def wheels(speed, steer, top=ARC_TOP):
    """speed mm/s forward, steer deg/s (+ = right). At full speed both wheels are scaled down together,
    so the steering is never cut off on one side. Returns (capped at top, average wheel deg/s asked)."""
    diff = steer * TURN_TO_MM
    l, r = (speed + diff) * MM_TO_DEG, (speed - diff) * MM_TO_DEG
    m = max(abs(l), abs(r))
    capped = m > top
    if capped:
        l, r = l * top / m, r * top / m
    left.run(l)
    right.run(r)
    return capped, (l + r) / 2


def clamp(v, lim):
    return max(-lim, min(lim, v))


def turn_to(target):
    """point turn on the gyro (only used if a wall is suddenly too close, and for the turn test)"""
    e = target - hub.imu.heading()
    if abs(e) > TURN_TOL:
        robot.turn(e)
    for _ in range(4):
        wait(30)
        e = target - hub.imu.heading()
        if abs(e) <= TURN_TOL:
            break
        robot.settings(turn_rate=FIX_RATE)
        robot.turn(e)
        robot.settings(turn_rate=TURN_RATE)
    stop()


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


def arc_params(top_deg):
    """arc speed (outer wheel at the live top speed), turning rate, and where the arc hands over (no overshoot)"""
    v = top_deg / MM_TO_DEG / (1 + AXLE / 2 / ARC_R) if ARC_AUTO else ARC_SPEED
    rate = v / ARC_R * 57.2958
    end = rate ** 2 / (2 * ACC_MM / TURN_TO_MM) + rate * MOTOR_LAG_S if END_AUTO else ARC_END_TOL
    return v, rate, end


TOP_MEM = [MOTOR_MAX]                             # learned straight top speed, kept between runs
BAL = [0.0, 0.0]                                  # boost: filtered wheel speed difference, learned motor difference


def boost_drive(steer, dt, power):
    """full power straight: the slower-wanted wheel gets a bit less power so the wheel speeds match the gyro"""
    want = 2 * steer * TURN_TO_MM * MM_TO_DEG     # deg/s left faster than right
    BAL[0] += 0.3 * ((left.speed() - right.speed()) - BAL[0])
    err = want - BAL[0]
    if abs(err) < 60:                             # no wind-up while the wheels change speed
        BAL[1] = clamp(BAL[1] + BAL_I * err * dt, 25)
    u = clamp(BAL_P * err + BAL[1], 40)
    left.dc(power if u >= 0 else power + u)
    right.dc(power - u if u >= 0 else power)


def run_square():
    """one continuous drive: straight -> arc -> straight -> arc ... the motors never stop at a corner"""
    gyro_ready()
    hub.light.on(Color.GREEN)
    robot.stop()                                  # the wheels are driven directly
    target, turns, hits, arcing, s0, s_sum = 0, 0, 0, False, 0, 0
    arc_v, arc_rate, arc_end = arc_params(ARC_TOP)
    half, i_term, tick = None, 0, StopWatch()      # half = side reading when centred (learned live)
    ls, rs, push = side_mm(lsonar), side_mm(rsonar), 0
    lap, cruise, top, trim = StopWatch(), StopWatch(), TOP_MEM[0], 0
    boosting, boost_t, vo, settle = False, StopWatch(), MOTOR_MAX, StopWatch()
    while Button.RIGHT not in hub.buttons.pressed():
        h = hub.imu.heading()
        if arcing:                                # ---- blended right turn ----
            s = odo() - s0
            vl, vr = left.speed(), right.speed()
            if ARC_BOOST and END_AUTO:            # hand over from the REAL turning rate (no overshoot at any speed)
                w = max(0, (vl - vr) / MM_TO_DEG / AXLE * 57.2958)
                arc_end = w * w / (2 * ACC_MM / TURN_TO_MM) + w * MOTOR_LAG_S
            if target + trim + 90 - h <= arc_end or s > ARC_LEN * 1.6:
                target += 90                      # arc done: straight on the new heading, no stop
                turns += 1
                arcing = False
                ls, rs, push = side_mm(lsonar), side_mm(rsonar), 0
                if turns % TURNS_PER_LAP == 0:
                    print("lap", turns // TURNS_PER_LAP, "time", lap.time() / 1000, "s  err", round(target + trim - h, 1))
                    lap.reset()
                continue
            ref = target + trim + min(90, 90 * s / ARC_LEN)       # where the heading should be along the arc
            corr = clamp(KP_ARC * (ref - h), MAX_STEER)
            if ARC_BOOST:                         # outer (left) wheel full power, inner wheel = exact radius + gyro
                vo += 0.3 * (vl - vo)
                left.dc(100)
                right.run(vo * ARC_RATIO - 2 * corr * TURN_TO_MM * MM_TO_DEG)
            else:
                wheels(arc_v, arc_rate + corr, top)
            cruise.reset()
            settle.reset()
            tick.reset()
            boosting = False
            wait(1)
            continue
        else:                                     # ---- straight on the gyro ----
            d = front_mm()
            if d <= EMERGENCY_MM:                 # wall suddenly too close: safe stop and point turn
                stop()
                target += 90
                turns += 1
                turn_to(target + trim)
                robot.stop()
                cruise.reset()
                ls, rs, push, hits = side_mm(lsonar), side_mm(rsonar), 0, 0
                continue
            pos = odo()
            if d <= ARC_START_MM + LOOK_MM:       # where the arc must start (odometry), averaged over the readings
                s_sum += pos + d - ARC_START_MM
                hits += 1
            elif hits < STOP_HITS:
                hits, s_sum = 0, 0                # noise: forget
            if hits >= STOP_HITS and pos >= s_sum / hits:   # exactly at that point: arc, still at full speed
                arcing, s0, hits, s_sum = True, s_sum / hits, 0, 0
                arc_v, arc_rate, arc_end = arc_params(top)
                vo = left.speed()
                continue
            ls += SIDE_SMOOTH * (side_mm(lsonar, ls) - ls)
            rs += SIDE_SMOOTH * (side_mm(rsonar, rs) - rs)
            lw, rw = ls < WALL_SEEN_MM, rs < WALL_SEEN_MM
            off = 0                               # mm left of the corridor centre (+ = aim right)
            if lw and rw:
                half = (ls + rs) / 2 if half is None else half + 0.05 * ((ls + rs) / 2 - half)
                off = (rs - ls) / 2
            elif half is not None and lw:         # one wall: keep the centred distance to it
                off = half - ls
            elif half is not None and rw:
                off = rs - half
            want = CENTER_GAIN * off              # stay centred
            near = 0
            if ls < SIDE_MIN_MM:                  # side wall too close: aim a few degrees away from it
                near += AVOID * (SIDE_MIN_MM - ls)
            if rs < SIDE_MIN_MM:
                near -= AVOID * (SIDE_MIN_MM - rs)
            want = clamp(want + near, MAX_AVOID_DEG)
            push += clamp(want - push, AVOID_RATE)
            e = target + trim + push - h
            dt = min(tick.time(), 50) / 1000
            tick.reset()
            if abs(e) < I_ZONE:                   # slow integral: no constant angle left over
                i_term = clamp(i_term + KI_STRAIGHT * e * dt, MAX_I)
            if lw and rw:                         # both walls: a steady centring push = gyro drift -> trim it out
                trim = clamp(trim + TRIM_RATE * clamp(CENTER_GAIN * off, MAX_AVOID_DEG) * dt, MAX_TRIM)
            steer = clamp(KP_STRAIGHT * e + i_term, MAX_STEER)
            if PRE_BRAKE:                         # brake to the arc speed just in time
                room = max(0, d - ARC_START_MM - BRAKE_LAG_MM)
                speed = min(FAST_SPEED, (arc_params(top)[0] ** 2 + 2 * BRAKE_ACCEL * room) ** 0.5)
            else:                                 # full speed into the arc (the arc slows only the inner wheel)
                speed = FAST_SPEED
            speed *= 1 - (1 - AVOID_SPEED) * min(1, abs(near) / MAX_AVOID_DEG)   # slow only if a wall is too close
            if abs(e) > 2:
                settle.reset()
            if (BOOST and abs(near) < 1 and d > ARC_START_MM + BOOST_END_MM
                    and (boosting or (near == 0 and settle.time() > BOOST_AFTER_MS))):
                if not boosting:                  # cruising: full battery power
                    boosting = True
                    boost_t.reset()
                boost_drive(steer, dt, min(100, BOOST_FROM + boost_t.time() * (100 - BOOST_FROM) / BOOST_RAMP_MS))
                wait(1)
                continue
            boosting = False
            capped, cmd = wheels(speed, steer, top)
            if not capped:
                cruise.reset()
            elif cruise.time() > CRUISE_MS:       # steady at full speed: find the fastest speed the motors hold
                got = (left.speed() + right.speed()) / 2
                if got < cmd - 30:                # motor maxed out -> a bit lower (keeps the steering clean)
                    top = max(ARC_TOP * 0.85, top - 4)
                elif got > cmd - 12:              # it keeps up -> a bit faster
                    top = min(STRAIGHT_MAX, top + 2)
                TOP_MEM[0] = top
        wait(1)
    stop(50)
    hub.light.on(Color.BLUE)
    wait_release()


def turn_test():
    gyro_ready()
    turn_to(90)
    print("90 ->", round(hub.imu.heading(), 1))
    hub.light.on(Color.BLUE)


hub.light.on(Color.BLUE)
print("LEFT: run   RIGHT: turn test")
while True:
    pressed = hub.buttons.pressed()
    if Button.LEFT in pressed:
        wait_release()
        run_square()
    elif Button.RIGHT in pressed:
        wait_release()
        turn_test()
    wait(40)

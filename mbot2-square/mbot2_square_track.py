# mBot2 (CyberPi) - square track: drive straight, front ultrasonic sees a wall -> exact 90 deg RIGHT turn, repeat forever.
#   A = start the square loop      B = stop (while running) / turn test (while idle)
#   Turns are gyro-closed-loop to absolute headings (90, 180, 270, 360 ...), so errors never add up lap after lap.
#   The gyro direction is learned at every start (small wiggle), so the steering sign is always right.
import cyberpi
import mbot2
import time

# ---------------- settings ----------------
RIGHT_TURN_SIGN = 1        # robot turns LEFT at walls? set -1
MOVE_SPEED = 60            # rpm on the straights
APPROACH_SPEED = 22        # rpm just before the wall (exact stop)
SLOW_CM = 35               # start slowing down this far from the wall
STOP_CM = 12               # stop and turn at this front distance (cm)
STOP_HITS = 2              # readings in a row below STOP_CM before it turns (ignores noise)
KP_STRAIGHT = 2.2          # rpm of steering per degree off the heading
KD_STRAIGHT = 0.8
MAX_STEER = 25             # rpm
TURN_MAX = 55              # rpm while turning
TURN_MIN = 9               # rpm at the end of a turn (no overshoot)
KP_TURN = 1.1              # rpm per degree still to turn
TURN_TOL = 1.0             # deg: the turn is done within this of 90
TURN_STABLE = 3            # readings in a row inside TURN_TOL
SETTLE_SEC = 0.15          # stand still before and after a turn
START_DELAY_SEC = 1.0
TURNS_PER_LAP = 4

# ---------------- state ----------------
yaw_dir = 1                # +1 / -1: gyro sign of a RIGHT turn (learned at start)
last_raw = 0.0
unwrapped = 0.0


def now():
    try:
        return time.ticks_ms() / 1000.0
    except AttributeError:
        return time.time()


def wrap(a):
    while a > 180:
        a -= 360
    while a < -180:
        a += 360
    return a


def reset_heading():
    global last_raw, unwrapped
    cyberpi.reset_yaw()
    time.sleep(0.05)
    last_raw = cyberpi.get_yaw()
    unwrapped = 0.0


def heading():
    """degrees turned to the RIGHT since the start (continuous, no wrap at 180)"""
    global last_raw, unwrapped
    raw = cyberpi.get_yaw()
    unwrapped += wrap(raw - last_raw)
    last_raw = raw
    return yaw_dir * unwrapped


def front_cm():
    v = []
    for _ in range(3):
        d = cyberpi.ultrasonic2.get(1)
        v.append(300 if (d is None or d <= 1) else d)    # 0 / no echo = nothing in front
    v.sort()
    return v[1]                                            # median of 3


def drive(speed, steer):
    """speed forward (rpm) + steer (rpm, + = right). EM1 left, EM2 right (mirrored)"""
    s = RIGHT_TURN_SIGN * steer
    mbot2.drive_speed(speed + s, -speed + s)


def spin(rate):
    """turn on the spot, + = right"""
    s = RIGHT_TURN_SIGN * rate
    mbot2.drive_speed(s, s)


def stop(t=SETTLE_SEC):
    mbot2.EM_stop(port="all")
    time.sleep(t)


def learn_gyro_sign():
    """short right wiggle: which way does the gyro count for a right turn? then back to 0"""
    global yaw_dir
    yaw_dir = 1
    reset_heading()
    t0 = now()
    while abs(heading()) < 6 and now() - t0 < 1.0:
        spin(18)
        time.sleep(0.01)
    stop(0.1)
    h = heading()
    if abs(h) < 2:
        cyberpi.console.println("Gyro not moving!")
        return False
    yaw_dir = 1 if h > 0 else -1
    turn_to(0)
    return True


def turn_to(target):
    """closed-loop gyro turn to an absolute heading: fast, slows down near the end, fixes overshoot"""
    stable, t0 = 0, now()
    while stable < TURN_STABLE and now() - t0 < 4.0:
        err = target - heading()
        if abs(err) <= TURN_TOL:
            stable += 1
            mbot2.EM_stop(port="all")
        else:
            stable = 0
            rate = max(TURN_MIN, min(TURN_MAX, KP_TURN * abs(err)))
            spin(rate if err > 0 else -rate)
        time.sleep(0.01)
    stop()
    err = target - heading()                     # check once more after it stood still
    if abs(err) > TURN_TOL:
        t1 = now()
        while abs(target - heading()) > TURN_TOL * 0.5 and now() - t1 < 1.0:
            spin(TURN_MIN if target - heading() > 0 else -TURN_MIN)
            time.sleep(0.01)
        stop(0.08)


def drive_to_wall(target, should_stop):
    """straight on the gyro heading until the front sensor sees the wall at STOP_CM. False = B pressed"""
    hits, last_err = 0, 0.0
    while True:
        if should_stop():
            return False
        d = front_cm()
        if d <= STOP_CM:
            hits += 1
            if hits >= STOP_HITS:
                stop()
                return True
        else:
            hits = 0
        err = target - heading()                 # + = robot points left of the line -> steer right
        steer = max(-MAX_STEER, min(MAX_STEER, KP_STRAIGHT * err + KD_STRAIGHT * (err - last_err)))
        last_err = err
        if d < SLOW_CM:                          # slow down towards the wall: exact stop distance
            speed = APPROACH_SPEED + (MOVE_SPEED - APPROACH_SPEED) * max(0.0, d - STOP_CM) / (SLOW_CM - STOP_CM)
        else:
            speed = MOVE_SPEED
        drive(speed, steer)
        time.sleep(0.01)


def b_pressed():
    return cyberpi.controller.is_press("b")


def wait_release(btn):
    while cyberpi.controller.is_press(btn):
        time.sleep(0.03)
    time.sleep(0.1)


def run_square():
    cyberpi.console.clear()
    cyberpi.console.println("Square: keep still")
    time.sleep(START_DELAY_SEC)
    if not learn_gyro_sign():
        return
    turns = 0
    while True:
        target = turns * 90                       # absolute heading of this side
        if not drive_to_wall(target, b_pressed):
            break
        turns += 1
        turn_to(turns * 90)                       # exact right turn to the next side
        cyberpi.console.clear()
        cyberpi.console.println("Lap " + str(turns // TURNS_PER_LAP) + " turn " + str(turns % TURNS_PER_LAP))
        cyberpi.console.println("err " + str(round(turns * 90 - heading(), 1)))
        if b_pressed():
            break
    stop(0.05)
    cyberpi.console.println("Stopped. A:run B:test")
    wait_release("b")


def turn_test():
    cyberpi.console.clear()
    cyberpi.console.println("Turn test")
    time.sleep(START_DELAY_SEC)
    if not learn_gyro_sign():
        return
    turn_to(90)
    cyberpi.console.println("90 -> " + str(round(heading(), 1)))
    cyberpi.console.println("A:run B:test")


cyberpi.console.clear()
cyberpi.console.println("A:run square")
cyberpi.console.println("B:turn test")
while True:
    if cyberpi.controller.is_press("a"):
        wait_release("a")
        run_square()
    elif cyberpi.controller.is_press("b"):
        wait_release("b")
        turn_test()
    time.sleep(0.04)

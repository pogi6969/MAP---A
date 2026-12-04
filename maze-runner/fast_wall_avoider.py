# SPIKE Prime FAST WALL AVOIDER - Pybricks
# Drives straight fast, steers away from side walls that get close,
# front wall -> stops, checks left / right, turns to the open side (both closed -> turn around), goes again.
# CENTER button stops it.
from pybricks.hubs import PrimeHub
from pybricks.pupdevices import Motor, UltrasonicSensor
from pybricks.parameters import Port, Direction, Button, Color
from pybricks.robotics import DriveBase
from pybricks.tools import wait

# ---- ports (same as your robot) ----
left_motor = Motor(Port.B)
right_motor = Motor(Port.E, Direction.COUNTERCLOCKWISE)
front = UltrasonicSensor(Port.C)
right = UltrasonicSensor(Port.A)
left = UltrasonicSensor(Port.D)

# ---- tune ----
WHEEL, AXLE = 56, 112        # mm
SPEED = 800                  # mm/s straight (super fast; lower if it hits walls)
FRONT_STOP = 140             # mm: front wall closer than this -> decide a turn
SLOW_ZONE = 400              # mm: start slowing down before the front wall
SIDE_NEAR = 90               # mm: side wall closer than this -> steer away
OPEN = 250                   # mm: side reading above this = no wall (open)
K = 2.5                      # deg/s of steer per mm too close
MAX_STEER = 150              # deg/s

hub = PrimeHub()
robot = DriveBase(left_motor, right_motor, WHEEL, AXLE)
robot.settings(straight_speed=SPEED, straight_acceleration=3000, turn_rate=600, turn_acceleration=4000)


def d(s):
    v = s.distance()
    return 2000 if v <= 0 else v          # no echo = far / open


def pick_turn():
    """front blocked: turn to the side with no wall (more room wins), both closed = turn around"""
    robot.stop()
    l, r = d(left), d(right)
    if l < OPEN and r < OPEN:
        robot.turn(180)
    elif r >= l:
        robot.turn(90)                    # right
    else:
        robot.turn(-90)                   # left


hub.light.on(Color.GREEN)
while Button.CENTER not in hub.buttons.pressed():
    f, l, r = d(front), d(left), d(right)
    if f < FRONT_STOP:
        pick_turn()
        continue
    steer = 0
    if l < SIDE_NEAR:
        steer += K * (SIDE_NEAR - l)      # left wall close -> steer right
    if r < SIDE_NEAR:
        steer -= K * (SIDE_NEAR - r)      # right wall close -> steer left
    steer = max(-MAX_STEER, min(MAX_STEER, steer))
    v = SPEED if f > SLOW_ZONE else max(250, SPEED * (f - FRONT_STOP) / (SLOW_ZONE - FRONT_STOP))
    robot.drive(v, steer)
    wait(5)
robot.stop()

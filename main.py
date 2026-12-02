# main.py - runs on the Raspberry Pi Pico W (MicroPython)
# Reads speed commands from the laptop over USB and drives the two
# 28BYJ-48 stepper motors through ULN2003 driver boards.
#
# Commands (one per line):
#   V <pan> <tilt>   set speeds in steps/sec (negative = other direction)
#   S                stop
#   H                go back to zero
#   Z                set the current position as zero
#   P                print the position
#
# If no V command arrives for 0.3 s the motors stop (in case the laptop crashes).
# Point the gimbal straight ahead before plugging in - that becomes zero.

import sys
import select
import time
from machine import Pin

MAX_SPEED = 1000        # steps/sec, keep the same as settings.py on the laptop
ACCELERATION = 8000     # steps/sec per second, so the motors don't skip
MIN_SPEED = 15          # slower than this counts as stopped
HOME_SPEED = 400
TIMEOUT_MS = 300

# Half-step pattern for the four coils (IN1, IN2, IN3, IN4)
STEPS = [
    (1, 0, 0, 0), (1, 1, 0, 0), (0, 1, 0, 0), (0, 1, 1, 0),
    (0, 0, 1, 0), (0, 0, 1, 1), (0, 0, 0, 1), (1, 0, 0, 1),
]


class Motor:
    def __init__(self, pins, limit, hold):
        self.pins = [Pin(p, Pin.OUT) for p in pins]
        self.limit = limit          # how far it may turn from zero, in steps
        self.hold = hold            # keep the coils on when stopped
        self.position = 0
        self.phase = 0
        self.speed = 0.0            # current speed
        self.target = 0             # speed we want
        self.homing = False
        self.last_step = time.ticks_us()
        self.last_update = time.ticks_us()
        self.last_move = time.ticks_ms()
        self.coils_off()

    def set_target(self, speed):
        speed = max(-MAX_SPEED, min(MAX_SPEED, speed))
        if abs(speed) < MIN_SPEED:
            speed = 0
        self.target = speed

    def coils_off(self):
        for pin in self.pins:
            pin.value(0)

    def step(self, direction):
        if abs(self.position + direction) > self.limit:
            return                  # don't go past the limit
        self.position += direction
        self.phase = (self.phase + direction) % 8
        for pin, value in zip(self.pins, STEPS[self.phase]):
            pin.value(value)
        self.last_move = time.ticks_ms()

    def update(self):
        now = time.ticks_us()

        # When homing, aim for zero and slow down as we get close
        if self.homing:
            distance = -self.position
            if distance == 0:
                self.homing = False
                self.speed = 0.0
                self.target = 0
            else:
                speed = min(HOME_SPEED, (2 * ACCELERATION * abs(distance)) ** 0.5)
                self.set_target(speed if distance > 0 else -speed)

        # Change speed gradually instead of jumping
        change = ACCELERATION * time.ticks_diff(now, self.last_update) / 1000000
        self.last_update = now
        if self.speed < self.target:
            self.speed = min(self.speed + change, self.target)
        else:
            self.speed = max(self.speed - change, self.target)

        if abs(self.speed) < MIN_SPEED:
            self.last_step = now
            # turn the coils off after 2 s still so the motor doesn't get hot
            if not self.hold and time.ticks_diff(time.ticks_ms(), self.last_move) > 2000:
                self.coils_off()
            return

        # Take a step when enough time has passed for the current speed
        if time.ticks_diff(now, self.last_step) >= 1000000 / abs(self.speed):
            self.step(1 if self.speed > 0 else -1)
            self.last_step = now


# Pan: GP2-GP5, can turn 180 deg each way. Tilt: GP6-GP9, 45 deg each way,
# and keeps its coils on so the camera doesn't droop.
pan = Motor((2, 3, 4, 5), limit=2048, hold=False)
tilt = Motor((6, 7, 8, 9), limit=512, hold=True)
led = Pin("LED", Pin.OUT)

poll = select.poll()
poll.register(sys.stdin, select.POLLIN)
line = ""
last_command = time.ticks_ms()


def run_command(text):
    global last_command
    parts = text.split()
    if not parts:
        return
    cmd = parts[0].upper()

    if cmd == "V" and len(parts) == 3:
        try:
            pan.homing = tilt.homing = False
            pan.set_target(int(parts[1]))
            tilt.set_target(int(parts[2]))
            last_command = time.ticks_ms()
        except ValueError:
            pass
    elif cmd == "S":
        pan.set_target(0)
        tilt.set_target(0)
    elif cmd == "H":
        pan.homing = tilt.homing = True
    elif cmd == "Z":
        pan.position = tilt.position = 0
    elif cmd == "P":
        print("POS", pan.position, tilt.position)


while True:
    # Read any characters that have arrived, one line at a time
    while poll.poll(0):
        ch = sys.stdin.read(1)
        if ch == "\n":
            run_command(line)
            line = ""
        elif ch != "\r" and len(line) < 40:
            line += ch

    # Safety stop if the laptop goes quiet
    quiet = time.ticks_diff(time.ticks_ms(), last_command) > TIMEOUT_MS
    if quiet:
        if not pan.homing:
            pan.set_target(0)
        if not tilt.homing:
            tilt.set_target(0)
    led.value(0 if quiet else 1)

    pan.update()
    tilt.update()

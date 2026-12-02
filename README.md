# Basketball Tracking Gimbal

A webcam on a two-axis gimbal that follows a basketball. The laptop finds the
ball with OpenCV and sends motor speeds over USB to a Raspberry Pi Pico W,
which drives two 28BYJ-48 stepper motors through ULN2003 boards.

## Folder layout

```
gimbal/
  setup.sh            checks/installs Python libraries
  flash.sh            copies pico/main.py onto the Pico
  run.sh              menu for running everything, saves logs
  laptop/
    ball_tracker.py   finds the ball and controls the motors
    settings.py       all the numbers you tune (colours, speeds, directions)
    test_motors.py    type commands to the Pico to test wiring
    list_cameras.py   shows which number each webcam is
  pico/
    main.py           runs on the Pico, drives the motors
  logs/               created by run.sh
```

## Quick start (Git Bash on Windows, or any Linux/Mac terminal)

```
bash setup.sh       # once
bash flash.sh       # whenever pico/main.py changes
bash run.sh         # every session
```

The Pico needs MicroPython flashed onto it first (hold BOOTSEL, plug in,
drag the Pico W .uf2 from micropython.org onto the RPI-RP2 drive).

## Wiring

| Pico pin | Goes to |
|---|---|
| GP2-GP5 (pins 4-7) | Pan ULN2003 IN1-IN4 |
| GP6-GP9 (pins 9-12) | Tilt ULN2003 IN1-IN4 |
| GND (pin 3) | Breadboard ground rail |

Both ULN2003 boards get 5 V and ground from the breadboard power module.
The Pico is powered by its USB cable only. All grounds must be connected.

## Tuning (settings.py)

| Problem | Change |
|---|---|
| Motor turns away from the ball | PAN_DIRECTION or TILT_DIRECTION to -1 |
| Too slow | raise KP |
| Swings back and forth | lower KP or LEAD |
| Lags a falling ball | raise LEAD a little (0.6 -> 0.8) |
| Loses the ball | redo colours with run.sh option 2 |

MAX_SPEED must be the same in settings.py and pico/main.py.

## How the tracking works

Each frame, the ball's distance from the centre is turned into degrees. The
motor speed is `KP * error + LEAD * ball_speed`, where ball_speed is how fast
the ball moves in the picture plus how fast the camera was already turning.
The second part lets it keep up with a ball that is speeding up, like one
falling after a toss. The Pico ramps speed up and down gradually so the
steppers don't skip, and stops the motors if the laptop goes quiet for 0.3 s.

## Pico commands

`V <pan> <tilt>` speed in steps/s, `S` stop, `H` home, `Z` set zero, `P` print position

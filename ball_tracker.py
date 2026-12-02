# ball_tracker.py
# Finds an orange basketball in the webcam image and tells the Pico how fast
# to turn the pan and tilt motors so the ball stays in the middle of the frame.
#
# Usage:
#   python ball_tracker.py --camera 1            track the ball
#   python ball_tracker.py --no-motors --tune    tune the colour, no Pico needed
#
# Keys: SPACE start/pause, h go home, z set zero here, m show mask,
#       p print colour values, q quit

import argparse
import math
import sys
import time

import cv2
import numpy as np
import serial
import serial.tools.list_ports

from settings import *

WINDOW = "Basketball tracker"
SLIDERS = ["H low", "S low", "V low", "H high", "S high", "V high"]


# ---------------- Pico connection ----------------

def find_pico_port():
    # The Pico shows up as a USB serial device with Raspberry Pi's vendor ID
    for port in serial.tools.list_ports.comports():
        if port.vid == 0x2E8A:
            return port.device
    return None


def send(pico, text):
    if pico is not None:
        pico.write((text + "\n").encode())


# ---------------- Camera and ball finding ----------------

def open_camera(number):
    if sys.platform.startswith("win"):
        camera = cv2.VideoCapture(number, cv2.CAP_DSHOW)   # opens faster on Windows
    else:
        camera = cv2.VideoCapture(number)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)                 # always use the newest frame
    return camera


def distance_ft(radius, focal):
    # Bigger ball in the picture = closer ball
    return BALL_DIAMETER_M * focal / (2 * radius) * 3.281


def find_ball(frame, lower, upper, focal):
    # Keep only the orange pixels
    hsv = cv2.cvtColor(cv2.GaussianBlur(frame, (7, 7), 0), cv2.COLOR_BGR2HSV)
    mask = cv2.inRange(hsv, np.array(lower), np.array(upper))

    # Remove small specks, then fill in the black lines on the ball
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=2)

    # Pick the biggest orange blob that is round and the right size
    best = None
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in contours:
        area = cv2.contourArea(c)
        (x, y), r = cv2.minEnclosingCircle(c)
        if area < 30:
            continue
        if area / (math.pi * r * r) < 0.45:      # not round enough
            continue
        if not MIN_DISTANCE_FT <= distance_ft(r, focal) <= MAX_DISTANCE_FT:
            continue
        if best is None or area > best[3]:
            best = (x, y, r, area)

    return best, mask


# ---------------- Motor control ----------------

def new_axis():
    # Everything we remember about one axis between frames
    return {"error": None, "ball_speed": 0.0, "rate": 0.0}


def axis_speed(axis, error, dt):
    # error = how many degrees the ball is from the centre on this axis.
    # The ball's real speed is how fast it moves in the picture
    # plus how fast we were turning the camera last frame.
    if axis["error"] is not None and dt > 0:
        seen = (error - axis["error"]) / dt + axis["rate"]
        axis["ball_speed"] = 0.6 * axis["ball_speed"] + 0.4 * seen
    axis["error"] = error

    # Turn toward the ball, plus a bit extra in the direction it's moving
    if abs(error) < DEADBAND_DEG and abs(axis["ball_speed"]) < 5:
        rate = 0.0
    else:
        rate = KP * error + LEAD * axis["ball_speed"]

    max_rate = MAX_SPEED / STEPS_PER_DEG
    rate = max(-max_rate, min(max_rate, rate))
    axis["rate"] = rate
    return int(rate * STEPS_PER_DEG)


# ---------------- Screen ----------------

def make_sliders():
    start = list(LOWER_ORANGE) + list(UPPER_ORANGE)
    for name, value in zip(SLIDERS, start):
        top = 179 if name.startswith("H") else 255
        cv2.createTrackbar(name, WINDOW, value, top, lambda v: None)


def read_sliders():
    values = [cv2.getTrackbarPos(name, WINDOW) for name in SLIDERS]
    return tuple(values[:3]), tuple(values[3:])


def draw(frame, ball, tracking, pan_speed, tilt_speed, fps, focal):
    h, w = frame.shape[:2]
    cx, cy = w // 2, h // 2
    white, green = (255, 255, 255), (0, 255, 0)

    cv2.drawMarker(frame, (cx, cy), white, cv2.MARKER_CROSS, 30, 1)
    cv2.circle(frame, (cx, cy), int(focal * math.tan(math.radians(DEADBAND_DEG))), white, 1)

    if ball is not None:
        x, y, r, _ = ball
        cv2.circle(frame, (int(x), int(y)), int(r), green, 2)
        cv2.line(frame, (cx, cy), (int(x), int(y)), green, 1)
        cv2.putText(frame, "%.1f ft" % distance_ft(r, focal), (int(x + r + 5), int(y)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, green, 1)

    if tracking:
        cv2.putText(frame, "TRACKING", (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 0), 2)
    else:
        cv2.putText(frame, "PAUSED (space to start)", (10, 20), cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, (0, 0, 255), 2)
    info = "pan %d  tilt %d  steps/s   %.0f fps" % (pan_speed, tilt_speed, fps)
    cv2.putText(frame, info, (10, h - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.45, white, 1)


# ---------------- Main loop ----------------

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--port", help="e.g. COM5")
    parser.add_argument("--no-motors", action="store_true")
    parser.add_argument("--tune", action="store_true")
    args = parser.parse_args()

    pico = None
    if not args.no_motors:
        port = args.port or find_pico_port()
        if port is None:
            print("Pico not found. Plug it in, use --port, or use --no-motors.")
            return
        pico = serial.Serial(port, 115200, timeout=0)
        print("Using Pico on", port)

    camera = open_camera(args.camera)
    if not camera.isOpened():
        print("Could not open camera", args.camera)
        return

    cv2.namedWindow(WINDOW)
    if args.tune:
        make_sliders()

    tracking = False
    show_mask = args.tune
    pan, tilt = new_axis(), new_axis()
    pan_speed = tilt_speed = 0
    smooth_x = smooth_y = None
    missing = 0
    fps = 0.0
    last_time = time.time()

    while True:
        ok, frame = camera.read()
        if not ok:
            print("Lost the camera.")
            break

        now = time.time()
        dt = now - last_time
        last_time = now
        fps = 0.9 * fps + 0.1 / max(dt, 0.001)

        h, w = frame.shape[:2]
        focal = (w / 2) / math.tan(math.radians(HORIZONTAL_FOV_DEG / 2))
        lower, upper = read_sliders() if args.tune else (LOWER_ORANGE, UPPER_ORANGE)
        ball, mask = find_ball(frame, lower, upper, focal)

        if ball is not None:
            missing = 0
            x, y = ball[0], ball[1]
            if smooth_x is None:
                smooth_x, smooth_y = x, y
            else:
                smooth_x = SMOOTHING * x + (1 - SMOOTHING) * smooth_x
                smooth_y = SMOOTHING * y + (1 - SMOOTHING) * smooth_y

            # Pixels from the centre -> degrees from the centre
            pan_error = math.degrees(math.atan((smooth_x - w / 2) / focal))
            tilt_error = -math.degrees(math.atan((smooth_y - h / 2) / focal))

            pan_speed = PAN_DIRECTION * axis_speed(pan, pan_error, dt)
            tilt_speed = TILT_DIRECTION * axis_speed(tilt, tilt_error, dt)
        else:
            # Keep the last speed for a few frames, then give up and stop
            missing += 1
            pan["error"] = tilt["error"] = None       # don't measure speed across a gap
            if missing > LOST_FRAMES:
                smooth_x = smooth_y = None
                pan, tilt = new_axis(), new_axis()
                pan_speed = tilt_speed = 0

        if tracking:
            send(pico, "V %d %d" % (pan_speed, tilt_speed))
        else:
            pan["rate"] = tilt["rate"] = 0.0          # camera isn't moving while paused
        if pico is not None and pico.in_waiting:
            print("Pico:", pico.read(pico.in_waiting).decode(errors="ignore").strip())

        if tracking:
            draw(frame, ball, tracking, pan_speed, tilt_speed, fps, focal)
        else:
            draw(frame, ball, tracking, 0, 0, fps, focal)
        cv2.imshow(WINDOW, frame)
        if show_mask:
            cv2.imshow("Mask", mask)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q") or key == 27:
            break
        elif key == ord(" "):
            tracking = not tracking
            pan, tilt = new_axis(), new_axis()
            if not tracking:
                send(pico, "S")
        elif key == ord("h"):
            tracking = False
            send(pico, "H")
        elif key == ord("z"):
            send(pico, "Z")
        elif key == ord("m"):
            show_mask = not show_mask
            if not show_mask:
                cv2.destroyWindow("Mask")
        elif key == ord("p"):
            print("LOWER_ORANGE =", lower)
            print("UPPER_ORANGE =", upper)

    send(pico, "S")
    if pico is not None:
        pico.close()
    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()

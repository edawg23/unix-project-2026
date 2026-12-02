# settings.py
# All the numbers we tune live here so ball_tracker.py doesn't need editing.
# Restart ball_tracker.py after changing anything.

# ----- Camera -----
FRAME_WIDTH = 640
FRAME_HEIGHT = 360
HORIZONTAL_FOV_DEG = 74.0     # JVCU100 is 82 deg diagonal, about 74 deg across

# ----- Ball -----
BALL_DIAMETER_M = 0.239       # size 7 basketball
MIN_DISTANCE_FT = 4.0         # ignore orange blobs that look closer than this
MAX_DISTANCE_FT = 25.0        # or farther than this

# Orange colour range in HSV (H 0-179, S 0-255, V 0-255)
# Find these with:  python ball_tracker.py --tune --no-motors
LOWER_ORANGE = (0, 122, 89)
UPPER_ORANGE = (94, 255, 255)

# ----- Motors -----
STEPS_PER_DEG = 4096 / 360    # 28BYJ-48 in half-step mode
MAX_SPEED = 1000              # steps/sec, keep the same as main.py on the Pico
PAN_DIRECTION = -1             # change to -1 if pan turns away from the ball
TILT_DIRECTION = -1            # change to -1 if tilt turns away from the ball

# ----- Tracking -----
KP = 4.0                      # how hard it turns toward the ball (too high = wobble)
LEAD = 0.2                    # how much it aims ahead of a moving ball (0 = off)
DEADBAND_DEG = 1.0            # close enough to centre to stop
SMOOTHING = 0.85              # 0-1, higher = reacts faster but jitters more
LOST_FRAMES = 8               # frames to keep going after the ball disappears

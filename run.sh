#!/bin/bash
# run.sh - menu for running everything, with a log file for each session.
# Usage:  bash run.sh

cd "$(dirname "$0")" || exit 1

PYTHON=""
for cmd in python python3 py; do
    if command -v "$cmd" > /dev/null 2>&1 && "$cmd" -c "import cv2" 2> /dev/null; then
        PYTHON="$cmd"
        break
    fi
done

if [ -z "$PYTHON" ]; then
    echo "Python with OpenCV not found. Run:  bash setup.sh"
    exit 1
fi

# Remember the camera number between runs
CAMERA_FILE=".camera"
if [ -f "$CAMERA_FILE" ]; then
    CAMERA=$(cat "$CAMERA_FILE")
else
    CAMERA=0
fi

mkdir -p logs

# Run the tracker and save everything it prints to logs/<date>_<name>.log
run_logged() {
    name="$1"
    shift
    log="logs/$(date +%Y-%m-%d_%H-%M-%S)_$name.log"
    echo "Logging to $log"
    (cd laptop && $PYTHON -u ball_tracker.py --camera "$CAMERA" "$@") 2>&1 | tee "$log"
}

while true; do
    echo
    echo "===== Basketball Tracker ===== (camera $CAMERA)"
    echo "  1) Track the ball"
    echo "  2) Tune colours (no motors)"
    echo "  3) Camera only (no motors)"
    echo "  4) Test motors"
    echo "  5) Find cameras"
    echo "  6) Change camera number"
    echo "  7) Upload main.py to the Pico"
    echo "  8) Show recent logs"
    echo "  q) Quit"
    read -r -p "Choose: " choice

    case "$choice" in
        1) run_logged track ;;
        2) run_logged tune --tune --no-motors ;;
        3) run_logged camera --no-motors ;;
        4) (cd laptop && $PYTHON -u test_motors.py) ;;
        5) (cd laptop && $PYTHON -u list_cameras.py) ;;
        6)
            read -r -p "Camera number: " new_camera
            if [[ "$new_camera" =~ ^[0-9]+$ ]]; then
                CAMERA="$new_camera"
                echo "$CAMERA" > "$CAMERA_FILE"
                echo "Camera set to $CAMERA"
            else
                echo "That's not a number."
            fi
            ;;
        7) bash flash.sh ;;
        8)
            if ls logs/*.log > /dev/null 2>&1; then
                echo "Most recent logs:"
                ls -t logs/*.log | head -5
                latest=$(ls -t logs/*.log | head -1)
                echo
                echo "Last 10 lines of $latest:"
                tail -n 10 "$latest"
            else
                echo "No logs yet."
            fi
            ;;
        q|Q) break ;;
        *) echo "Not an option." ;;
    esac
done

#!/bin/bash
# flash.sh - copies pico/main.py onto the Pico and restarts it.
# Uses mpremote (MicroPython's command line tool), so VS Code isn't needed.
# Usage:  bash flash.sh          find the Pico automatically
#         bash flash.sh COM5     use a specific port

cd "$(dirname "$0")" || exit 1

PYTHON=""
for cmd in python python3 py; do
    if command -v "$cmd" > /dev/null 2>&1 && "$cmd" -c "import mpremote" 2> /dev/null; then
        PYTHON="$cmd"
        break
    fi
done

if [ -z "$PYTHON" ]; then
    echo "mpremote is not installed. Run:  bash setup.sh"
    exit 1
fi

if [ ! -f pico/main.py ]; then
    echo "Can't find pico/main.py - run this from the gimbal folder."
    exit 1
fi

PORT="${1:-auto}"
echo "Copying pico/main.py to the Pico (port: $PORT)..."
echo "(Close VS Code's Pico window first, or the port will be busy.)"

if $PYTHON -m mpremote connect "$PORT" fs cp pico/main.py :main.py + reset; then
    echo "Done. The Pico restarted and main.py is running."
else
    echo "Upload failed. Is the Pico plugged in, and is nothing else using the port?"
    exit 1
fi

#!/bin/bash
# setup.sh - checks that Python and the libraries the tracker needs are installed,
# and installs anything that's missing.
# Usage:  bash setup.sh

# Find Python 3 ("python" on Windows, usually "python3" on Linux/Mac)
PYTHON=""
for cmd in python python3 py; do
    if command -v "$cmd" > /dev/null 2>&1 && "$cmd" -c "import sys; assert sys.version_info >= (3, 8)" 2> /dev/null; then
        PYTHON="$cmd"
        break
    fi
done

if [ -z "$PYTHON" ]; then
    echo "Python 3 was not found. Install it from python.org and try again."
    exit 1
fi
echo "Found $($PYTHON --version)"

# Each entry is "pip package name:import name"
PACKAGES="opencv-python:cv2 numpy:numpy pyserial:serial mpremote:mpremote"
MISSING=0

for entry in $PACKAGES; do
    package="${entry%%:*}"
    module="${entry##*:}"

    if $PYTHON -c "import $module" 2> /dev/null; then
        echo "  [ok]      $package"
    else
        echo "  [missing] $package - installing..."
        if ! $PYTHON -m pip install --quiet "$package"; then
            echo "  Could not install $package"
            MISSING=$((MISSING + 1))
        fi
    fi
done

if [ "$MISSING" -gt 0 ]; then
    echo "$MISSING package(s) failed to install."
    exit 1
fi
echo "Everything is installed."

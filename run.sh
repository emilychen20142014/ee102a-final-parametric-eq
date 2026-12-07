#!/usr/bin/env bash
# sets up the virtual environment, installs dependencies, and launches the EQ.
# call ./run.sh [song.mp3] in terminal window
set -euo pipefail

# optional audio file argument: ./run.sh path/to/song.mp3 opens that file right away
AUDIO_ARGS=()
if [ $# -ge 1 ]; then
    if [ ! -f "$1" ]; then
        echo "error: file not found: $1" >&2
        exit 1
    fi
    AUDIO_ARGS=("$(cd "$(dirname "$1")" && pwd)/$(basename "$1")")
fi

# always run from the project folder, no matter where the script is called from
cd "$(dirname "$0")"

VENV_DIR="venv"

if ! command -v python3 >/dev/null 2>&1; then
    echo "error: python3 not found. Install Python 3 first." >&2
    exit 1
fi

# 1. create the virtual environment (only the first time)
if [ ! -d "$VENV_DIR" ]; then
    echo "==> Creating virtual environment in $VENV_DIR/"
    python3 -m venv "$VENV_DIR"
fi

# 2. activate it
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

# 3. install/update dependencies
echo "Installing dependencies"
python -m pip install --upgrade pip --quiet
python -m pip install -r requirements.txt --quiet

# 4. launch the equalizer (close the plot window to stop)
echo "Starting equalizer (close the plot window to quit)"
python pcm_converter.py ${AUDIO_ARGS[@]+"${AUDIO_ARGS[@]}"}

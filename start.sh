#!/usr/bin/env sh
# One command to run the Bengaluru clean-air routing app: ./start.sh
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python)
[ -z "$PY" ] && { echo "Python 3.10+ is required"; exit 1; }
exec "$PY" bangalore/launch.py "$@"

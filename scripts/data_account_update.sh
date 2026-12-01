#!/bin/bash
# Mac, DATA ACCOUNT: get the newest version of the app from GitHub.
set -e
APP="$(cd "$(dirname "$0")/.." && pwd)"
git -C "$APP" checkout --quiet main
git -C "$APP" pull --ff-only
"$APP/.venv/bin/python" -m pip install --quiet -r "$APP/requirements.txt"
echo "Now on: $(git -C "$APP" log -1 --format='%h %s')"

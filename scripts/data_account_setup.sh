#!/bin/bash
# Mac. Run in the DATA ACCOUNT, from the copy of the code there:
#     bash ~/Documents/3D_Meshes/scripts/data_account_setup.sh
# Safe to run again. Holds no data, uploads nothing (it downloads Python packages).
set -e

APP="$(cd "$(dirname "$0")/.." && pwd)"
DATA="$HOME/Documents/Subdron data"
LAUNCHER="$HOME/Desktop/Subdron Sonar Studio.command"

if id -Gn | tr ' ' '\n' | grep -qx admin; then
    echo "WARNING: this account is an administrator. Make the data account a Standard user."
fi

PYTHON="${PYTHON:-}"
for candidate in /usr/local/bin/python3.12 /opt/homebrew/bin/python3.12 "$(command -v python3.12 || true)"; do
    if [ -z "$PYTHON" ] && [ -n "$candidate" ] && [ -x "$candidate" ]; then PYTHON="$candidate"; fi
done
if [ -z "$PYTHON" ] || [ ! -x "$PYTHON" ]; then
    echo "Python 3.12 was not found. Install it for all users (python.org installer), then run this again."
    exit 1
fi

echo "1/3  Installing the Python packages. This can take several minutes..."
[ -d "$APP/.venv" ] || "$PYTHON" -m venv "$APP/.venv"
"$APP/.venv/bin/python" -m pip install --quiet --upgrade pip
"$APP/.venv/bin/python" -m pip install -r "$APP/requirements.txt"

echo "2/3  Making the data folder and telling the app about it..."
mkdir -p "$DATA"
chmod 700 "$DATA"
printf '%s\n' "$DATA" > "$HOME/.subdron_data_folder"
# Nothing is ever pushed from this account
git -C "$APP" config core.hooksPath .githooks
if git -C "$APP" remote get-url origin >/dev/null 2>&1; then
    git -C "$APP" remote set-url --push origin "no-pushing-from-the-data-account"
fi

echo "3/3  Putting a launcher on the Desktop..."
{
    echo '#!/bin/bash'
    printf 'cd %q && exec .venv/bin/python app.py\n' "$APP"
} > "$LAUNCHER"
chmod 700 "$LAUNCHER"

echo
echo "Done."
echo "Put the data in:  $DATA"
echo "Start the app with 'Subdron Sonar Studio' on the Desktop."

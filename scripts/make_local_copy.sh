#!/bin/bash
# Mac / Linux / Git Bash: pack the current branch (code only) into one file, to give to a team
# member or to move to the data account without GitHub.
#     bash scripts/make_local_copy.sh [folder to put it in]
set -e
cd "$(dirname "$0")/.."
OUT_DIR="${1:-$HOME/Desktop}"
BRANCH="$(git branch --show-current)"
[ -n "$BRANCH" ] || { echo "Switch to a branch first."; exit 1; }
PY=""
for candidate in python3 python py; do
    if "$candidate" -c "" >/dev/null 2>&1; then PY="$candidate"; break; fi
done
[ -n "$PY" ] || { echo "Python was not found."; exit 1; }
"$PY" tools/data_guard.py --history   # stops here if any commit holds a data file
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "Note: changes that are not committed are not in the copy."
fi
OUT="$OUT_DIR/subdron-app-$(git rev-parse --short HEAD).bundle"
git bundle create --quiet "$OUT" "refs/heads/$BRANCH"
chmod 644 "$OUT"
echo "Written: $OUT   (branch $BRANCH)"
echo "A first install from it:  git clone -b $BRANCH <file> <folder>"

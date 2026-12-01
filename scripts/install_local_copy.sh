#!/bin/bash
# Mac, DATA ACCOUNT: install a version that is not on GitHub, from a .bundle file.
#     bash ~/Documents/3D_Meshes/scripts/install_local_copy.sh /Users/Shared/<file>.bundle
# The code in it will run next to the data: only install a file a team member gave you.
set -e
APP="$(cd "$(dirname "$0")/.." && pwd)"
BUNDLE="$1"
if [ ! -f "$BUNDLE" ]; then
    echo "Give the path of the .bundle file."
    exit 1
fi
if [ -n "$(git -C "$APP" status --porcelain --untracked-files=no)" ]; then
    echo "The app's files were changed in this account, so nothing was installed."
    exit 1
fi
BRANCH="$(git bundle list-heads "$BUNDLE" | awk '$2 ~ /^refs\/heads\// {print $2; exit}')"
git -C "$APP" fetch --quiet "$BUNDLE" "$BRANCH"
git -C "$APP" checkout --quiet -B local-copy FETCH_HEAD
echo "Installed: $(git -C "$APP" log -1 --format='%h %s')"
echo "Close the app if it is open, then start it again."

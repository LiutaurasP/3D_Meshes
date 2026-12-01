#!/bin/bash
# Mac. Run in your USUAL account (where you code):  bash scripts/check_isolation.sh <data account name>
# It only checks whether the account's Documents folder is closed to you. It prints no file names.
USER_NAME="${1:-subdron}"
FOLDER="/Users/$USER_NAME/Documents"
if [ "$(id -u)" = 0 ]; then echo "FAIL: run this without sudo."; exit 1; fi
if [ "$(whoami)" = "$USER_NAME" ]; then echo "FAIL: run this in your usual account, not the data account."; exit 1; fi
if ! id "$USER_NAME" >/dev/null 2>&1; then echo "FAIL: there is no account called $USER_NAME."; exit 1; fi
if ls "$FOLDER" >/dev/null 2>&1; then
    echo "FAIL: this account can open $FOLDER. Do not put data there yet."
    exit 1
fi
if id -Gn "$USER_NAME" | tr ' ' '\n' | grep -qx admin; then
    echo "FAIL: $USER_NAME is an administrator. Make it a Standard user."
    exit 1
fi
if sudo -n true 2>/dev/null; then
    echo "FAIL: sudo works here without a password right now, so programs can get past the block."
    exit 1
fi
echo "OK: $FOLDER is closed to this account."
echo "This does not look for copies elsewhere (Downloads, mail, cloud, shared folders, USB drives)."

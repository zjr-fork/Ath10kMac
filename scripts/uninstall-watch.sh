#!/bin/sh
set -eu
PLIST="$HOME/Library/LaunchAgents/com.ath10kmac.diagnostics.plist"
UID_NOW=$(id -u)
if [ -f "$PLIST" ]; then
    launchctl bootout "gui/$UID_NOW" "$PLIST" >/dev/null 2>&1 || true
    rm -f "$PLIST"
fi
echo "Ath10kMac diagnostics watcher disabled."
echo "Existing logs were kept in: $HOME/Library/Logs/Ath10kMac"

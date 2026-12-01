#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname "$0")/.." && pwd)
WATCH="$ROOT/scripts/ath10k-watch.sh"
PLIST_DIR="$HOME/Library/LaunchAgents"
PLIST="$PLIST_DIR/com.ath10kmac.diagnostics.plist"
LOG_DIR="$HOME/Library/Logs/Ath10kMac"
mkdir -p "$PLIST_DIR" "$LOG_DIR"
chmod 700 "$LOG_DIR"

# Generate the LaunchAgent with plistlib so paths containing spaces are safe.
python3 - "$WATCH" "$LOG_DIR" "$PLIST" <<'PY'
import plistlib, sys
watch, log_dir, output = sys.argv[1:]
data = {
    "Label": "com.ath10kmac.diagnostics",
    "ProgramArguments": ["/bin/sh", watch],
    "RunAtLoad": True,
    "KeepAlive": True,
    "ProcessType": "Background",
    "ThrottleInterval": 15,
    "StandardOutPath": log_dir + "/launchd.stdout.log",
    "StandardErrorPath": log_dir + "/launchd.stderr.log",
}
with open(output, "wb") as f:
    plistlib.dump(data, f, fmt=plistlib.FMT_XML, sort_keys=True)
PY
chmod 600 "$PLIST"
UID_NOW=$(id -u)
launchctl bootout "gui/$UID_NOW" "$PLIST" >/dev/null 2>&1 || true
launchctl bootstrap "gui/$UID_NOW" "$PLIST"
launchctl enable "gui/$UID_NOW/com.ath10kmac.diagnostics"
echo "Ath10kMac diagnostics watcher installed and started."
echo "Log file: $LOG_DIR/watch.log"
echo "It starts automatically whenever this macOS user logs in."

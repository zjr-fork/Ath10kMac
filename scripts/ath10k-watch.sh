#!/bin/sh
# User-space diagnostic watcher for Ath10kMac. No network settings are changed.
set -u
umask 077

LOG_DIR="${HOME}/Library/Logs/Ath10kMac"
LOG_FILE="${LOG_DIR}/watch.log"
INTERVAL="${ATH10K_WATCH_INTERVAL:-15}"
mkdir -p "$LOG_DIR" || exit 1
chmod 700 "$LOG_DIR"

stamp() { date '+%Y-%m-%d %H:%M:%S'; }
write_log() { printf '[%s] %s\n' "$(stamp)" "$*" >> "$LOG_FILE"; }
rotate_log() {
    size=$(wc -c < "$LOG_FILE" 2>/dev/null | tr -d ' ')
    [ "${size:-0}" -lt 20971520 ] && return
    i=4
    while [ "$i" -ge 1 ]; do
        prev=$((i - 1))
        [ -f "${LOG_FILE}.${prev}" ] && mv -f "${LOG_FILE}.${prev}" "${LOG_FILE}.$i"
        i=$((i - 1))
    done
    mv -f "$LOG_FILE" "${LOG_FILE}.1"
    : > "$LOG_FILE"
    chmod 600 "$LOG_FILE"
}
probe() {
    ping -n -c 1 -W 1000 "$1" >/dev/null 2>&1
}
snapshot() {
    reason="$1"
    {
        printf '\n========== DIAGNOSTIC EVENT: %s ==========\n' "$reason"
        printf 'Time: '; stamp
        echo '-- loaded driver --'
        kmutil showloaded 2>&1 | grep -i ath10k || true
        echo '-- Ath10k IORegistry diagnostics --'
        ioreg -r -c Ath10kPCIDevice -l -w 0 2>&1 | grep -E 'Ath10k|IOName|IOClass|IOProviderClass' || true
        echo '-- network interfaces --'
        ifconfig -a 2>&1
        echo '-- default route --'
        route -n get default 2>&1
        echo '-- routing table --'
        netstat -rn -f inet 2>&1
        echo '-- network state --'
        scutil --nwi 2>&1
        echo '-- recent Ath10kMac kernel messages (last 5 minutes) --'
        log show --last 5m --style compact --info --debug \
          --predicate 'process == "kernel" AND eventMessage CONTAINS[c] "Ath10kMac:"' 2>&1 || true
        echo "========== END DIAGNOSTIC EVENT =========="
    } >> "$LOG_FILE"
}
KLOG_PID=""
cleanup() {
    if [ -n "$KLOG_PID" ]; then kill "$KLOG_PID" 2>/dev/null || true; fi
}
trap cleanup EXIT INT TERM

write_log "Ath10kMac watcher started; interval=${INTERVAL}s; log=$LOG_FILE"
# Preserve the driver's kernel log stream between periodic snapshots.
(log stream --style compact --level debug \
  --predicate 'process == "kernel" AND eventMessage CONTAINS[c] "Ath10kMac:"' 2>&1 \
  | while IFS= read -r line; do printf '[kernel] %s\n' "$line" >> "$LOG_FILE"; done) &
KLOG_PID=$!

bad_count=0
failure_active=0
iteration=0
while :; do
    rotate_log
    iteration=$((iteration + 1))
    gateway=$(route -n get default 2>/dev/null | awk '/gateway:/{print $2; exit}')
    if [ -n "$gateway" ] && probe "$gateway"; then gateway_ok=1; else gateway_ok=0; fi
    if probe 1.1.1.1; then internet_ok=1; else internet_ok=0; fi

    dns_ok="not-checked"
    if [ $((iteration % 4)) -eq 1 ]; then
        if dscacheutil -q host -a name apple.com 2>/dev/null | grep -q 'ip_address:'; then
            dns_ok=1
        else
            dns_ok=0
        fi
    fi

    if [ "$gateway_ok" -eq 0 ] || { [ "$internet_ok" -eq 0 ] && [ "$dns_ok" = "0" ]; }; then
        bad_count=$((bad_count + 1))
    else
        bad_count=0
    fi

    {
        printf '[%s] SAMPLE gateway=%s gateway_ok=%s internet_ping_ok=%s dns_ok=%s bad_streak=%s\n' \
          "$(stamp)" "${gateway:-none}" "$gateway_ok" "$internet_ok" "$dns_ok" "$bad_count"
        ioreg -r -c Ath10kPCIDevice -l -w 0 2>/dev/null | \
          grep -E '"Ath10k(DriverVersion|WMIRuntimeActive|WMIRuntimeStatus|WMIRuntimePollCount|WMIRuntimeRxCount|HTTRxDoneTimeouts|HTTRxCompletionNotDone|HTTRxCompletionWaits|HTTRxDoneConsecutiveWaits|HTTRxPendingMPDUs|RuntimeIRQWorkers|DataTx|DataRx|RuntimeWorker|RxWorker|RxReserve|RxDelivery|Power|PCIe)' || true
    } >> "$LOG_FILE"

    if [ "$bad_count" -ge 2 ] && [ "$failure_active" -eq 0 ]; then
        failure_active=1
        snapshot "NETWORK FAILURE DETECTED (two consecutive failed samples)"
    elif [ "$failure_active" -eq 1 ] && [ "$bad_count" -eq 0 ]; then
        failure_active=0
        snapshot "NETWORK PROBE RECOVERED"
    fi

    # Periodically record complete interface/route context even without an outage.
    if [ $((iteration % 20)) -eq 0 ]; then
        {
            printf '\n[%s] PERIODIC STATUS\n' "$(stamp)"
            kmutil showloaded 2>&1 | grep -i ath10k || true
            ioreg -r -c Ath10kPCIDevice -l -w 0 2>&1 | grep -E 'Ath10k|IOName|IOClass' || true
            route -n get default 2>&1 || true
            ifconfig -l 2>&1 || true
        } >> "$LOG_FILE"
    fi
    sleep "$INTERVAL"
done

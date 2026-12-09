# BootFix-B — sleep/wake recovery candidate

Base: Ath10kMac_BootFix-A.1_verified.zip. Build tag: BootFix-B. Bundle ID, version and control ABI unchanged. No EFI, firmware, RF, security protocol, RX/TX or boot timing changes.

## Changes
- Handle priority root-domain capability notifications using the bundled IOPM ABI. Only CPU loss (WillChange) and CPU gain (DidChange) drive the existing gated sleep/wake state machine. Initial capability announcements, malformed payloads and display/audio-only changes do not initiate hardware I/O.
- Keep the capability-sleep indication latched until CPU gain or sleep cancellation; a legacy wake alone cannot authorize restart while CPU capability is pending. Existing DMA quarantine and guarded restart remain in effect. Capability callback completes synchronously (`maxWaitForReply=0`); errors remain recorded, never authorize unsafe restart. Legacy sleep ACK and device `setPowerState` failure timeout are intentionally unchanged pending real-hardware validation.
- Publish raw notification count, message ID, capability masks/flags, capability sleeping state and last transition result. Counters are per driver instance. Existing PCI provider `Ath10kRecoverySleepCount`/`Ath10kRecoveryWakeCount` survive rematch; they may be overwritten by later recovery cycles.
- App workspace wake recovery waits for readiness and the existing DMA safety checks. With an owned saved connection and available credentials, request normal disconnect and fresh association. Otherwise preserve a reported connected link and attempt the same fresh scan used by manual refresh. After a safe driver rematch, perform a fresh scan rather than consuming pre-wake results. Up to three scan-start attempts, retry empty disconnected or failed/cancelled scans within the recovery deadline. No new credentials are stored outside the existing Keychain flow; deliberate disconnect suppresses auto-reconnect for this App session. No Internet reachability probe is implemented; link/scan success alone is not proof of Internet connectivity.
- Update App English/Chinese strings; log workspace wake, disconnect and scan attempts. Existing generic recovery logic remains for non-workspace-wake paths.

## Build on macOS
```
make clean
make -j2 kext
make app
```
Use the known-bootable EFI and replace only `build/out/Ath10kMac.kext`. Quit the old App before installing and launching `build/Ath10k Connectivity.app`. Keep the previous EFI/App as rollback. Do not run two connectivity App instances. Test first with a recovery USB EFI if available.

## Validation performed in Linux host environment
- Python unittest discovery: 33/33 passed (includes source-level App wiring checks, not App execution).
- UserClient access script passed.
- ASan/UBSan host regressions: power, wmi_runtime, recovery, control, runtime_irq, runtime_power, reset_sequence: 7/7 passed. Actual production methods extracted where supported; IOKit and PCI are mocks.
- Clang cross-compilation of five C++ driver translation units to x86_64 macOS 11 Mach-O objects, including 4096-byte frame limit, passed. Not final Kext link, signing, Cocoa build, or hardware testing.
- Full C++ suite not rerun; baseline station_maintenance TIM/DTIM assertion previously failed. App needs native Xcode build and real wake validation.

## Test after sleep/wake
Record before sleep and immediately after wake, without manual scan:
```
ioreg -r -c Ath10kPCIDevice -l -w0 | grep -E '"Ath10k(BuildTag|Power.*|RuntimeActive|RuntimeIRQArmed|ConnectionState|ConnectionError|DMAQuarantine)"'
ioreg -lw0 -p IOService | grep -E '"Ath10kRecovery(SleepCount|WakeCount|Phase|Detail)"'
route -n get default
ping -c 3 -S "$(ipconfig getifaddr en2)" 192.168.1.1
```
Adjust interface and gateway if changed. If possible disconnect the USB Wi-Fi adapter while testing to isolate the QCA9377 path. Verify cold boot, repeated reboot, sleep/wake and saved-network recovery; stop testing if a DMA quarantine or kernel panic occurs. No manual scan should be required when recovery succeeds.

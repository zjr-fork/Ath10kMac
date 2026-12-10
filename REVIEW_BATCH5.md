# Ath10kMac V2 — Batch 5 scan-state fixes

## Scope

Authorized items: 07, 20, 21. Based on `Ath10kMac_review_fixed_v2.zip`. No firmware or MacKernelSDK changes. App changes are limited to presenting completed scan failures and preventing use of partial BSS results; Control ABI and version remain unchanged.

## Changes

1. **Independent STOP_SCAN ownership accounting (20)**
   - START_SCAN `creditReturned` remains immutable after STOP_SCAN submission.
   - New `stopCreditReturned` tracks STOP_SCAN HTC credit independently from CE3 descriptor consumption.
   - `_wmiScan.txOwned` is cleared only after both STOP descriptor consumption and STOP credit return.
   - CE3 `srcWriteIndex`, `currentSrcRead`, `stopSlot`, `stopNext`, and post-consumption monotonicity are validated.
   - After both conditions are complete, the old scan stops inspecting the shared CE3 ring/credit ledger while waiting for its terminal event; later WMI commands may reuse them.

2. **Bounded cancellation and timeout path (21)**
   - Added `kWMIScanStopHostMs=5000`.
   - WMI-owned and CE3-ring-busy waits no longer return before timeout evaluation.
   - The cancellation deadline covers START transport drain, WMI serialization (including pending credit and connection/radio maintenance), CE3 ring availability, STOP TX consumption, STOP credit return, and terminal event delivery. STOP is not newly submitted once the cancellation deadline has expired.
   - Timeout returns a distinct reason and uses the existing Runtime quiesce/reset path. DMA ownership is never force-cleared by the timeout handler.
   - A cancel received before START_SCAN submission completes locally without posting DMA.

3. **Recoverable scan outcomes (07)**
   - A well-formed firmware terminal scan failure is marked `failed=true`, `completed=true` only after all relevant TX/credit ownership is returned. The WMI Runtime remains active and the App can request another scan.
   - An empty legal-channel plan is reported as a completed scan failure without touching DMA.
   - The App reads the existing Info ABI 1 scan flags. On a completed failed scan it clears partial BSS results, presents a retry action, and does not use the partial list for automatic reconnect. Wake recovery also recognizes the failed-scan flag.
   - Malformed events, CE/DMA/index/sync/doorbell failures and ownership timeouts remain fatal and follow the existing reset/quarantine path.

## Real Kext interface verification

- `_wmiTxBuffer`: `Ath10kDMABuffer`, uses `length()`.
- `_ceSrcRings[3]`: `Ath10kCERing`, uses `bytes()`, `entries()`, `virtualAddress()`, `syncFromDevice()`, `syncForDevice()`. No `length()` call is made on `Ath10kCERing`.
- CE3 descriptor type remains `Ath10k::CEDescriptor32`; CE3 ring size is bounded by `kCEHostConfig[3].srcEntries`.

## Files changed

- `src/kext/Ath10kPCIDevice.cpp`
- `src/kext/Ath10kWMI.hpp`
- `src/kext/Ath10kScanPlan.hpp`
- `app/Ath10kAppWire.hpp`
- `app/Main.mm`
- `tests/test_app_wire.cpp`
- `tests/test_wmi_scan.cpp`
- `tests/run-review-fixes.sh` (scope comment only)
- `REVIEW_FIXES.md`
- `REVIEW_BATCH5.md` (new)

## Verification

- `CXX=clang++ sh tests/run-review-fixes.sh`: PASS (`app_wire`, `rx_pipeline`, `wmi_scan` under ASan/UBSan; Python localization 4/4). The macOS-only `app_ssid` Foundation/Security test is skipped on Linux. `wmi_scan` verifies both CE/credit completion orders, later WMI reuse after STOP ownership is returned, bounded waits, exact-deadline behavior, terminal failures, and the pre-submit cancel path.
- Additional host targets `wmi_channels`, `wmi_runtime`, `wmi_vdev`, and `wmi_echo`: PASS under ASan/UBSan. A full `tests/run-tests.sh` attempt passed all 49 Python tests with a temporary fixture for the known absent release workflow, then the C++ build phase exceeded the execution time limit; no full-suite pass is claimed.
- `CXX=clang++ sh tests/run-tests.sh`: 49 Python tests passed when the known missing workflow file was supplied as a temporary test-only fixture. The full C++ portion did not complete within the execution time limit, so no full-suite pass is claimed.
- macOS Kext build and real hardware timing/DMA tests remain for the user's macOS environment.

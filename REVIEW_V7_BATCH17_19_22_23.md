# Ath10kMac V7 — Batch 17 / 19 / 22 / 23

基线：`Ath10kMac_review_fixed_v6_progress_updated.zip`。本批按用户确认仅处理 17、19、22、23；18 等待原始仓库 Workflow，11 继续暂缓。

## 17 — Makefile transitive dependencies

- Added `DEPFLAGS = -MMD -MP`.
- Every C and C++ object compile command now emits a matching `.d` file.
- Added `DEPS := $(OBJS:.o=.d)` and `-include $(DEPS)`.
- Kept existing explicit prerequisites and firmware payload preparation ordering. Compiler-generated depfiles now cover direct/transitive headers and headers added in future changes; `-MP` adds empty rules for headers so a removed header does not make dependency parsing fail before source correction.
- Test: `tests/test_makefile_dependencies.py` checks project Makefile wiring and uses clang++/make fixture to prove initial depfile generation, header-triggered rebuild, and safe missing-header dependency parsing.

## 19 — DEBUG_LOG / DEBUG_LEVEL enforcement

- Added `ATH10K_LOG_RAW_AT(level, fmt, ...)` to `Ath10kDebug.hpp`. It preserves existing raw message text and uses the same `ATH10K_DEBUG_LOG` compile-time switch and `ATH10K_DEBUG_LEVEL` filter as tagged logging macros.
- Migrated all 425 direct Kext `IOLog` callsites in `Ath10kPCIDevice.cpp`, `Ath10kNetwork.cpp`, `Ath10kUserClient.cpp`, and `Ath10kPower.cpp` to the wrapper.
- Severity assignment: Error 170, Warn 27, Info 162, Verbose 66.
- No direct `IOLog` call remains outside `Ath10kDebug.hpp`.
- Test: `tests/test_debug_log.cpp` built and run with `DEBUG_LOG=0`, and with `DEBUG_LOG=1` at levels 1, 2 and 3. `tests/test_logging_contract.py` verifies no callsite bypass and the switch contract.
- App `NSLog` is outside the Kext `DEBUG_LOG` build flag; this batch only standardizes App connection event names.

## 22 — connection event names

- Kext connection events now use `Ath10kMac: [connection] <stable-event-name>`.
- App wake/connection lifecycle events use `Ath10kConnectivity: [connection] <stable-event-name>`.
- Standardized association, WPA2 authorization, EAPOL, rollback, disconnect, CSA, peer/security indication, TX watchdog and wake scan labels.
- No connection state-machine behavior or log payload fields changed.
- Test: `tests/test_logging_contract.py` asserts required event categories/names.

## 23 — scan planned-channel coverage

- Added regulatory/mode/band/active filtered planned-mask construction and mask count/coverage helpers to `Ath10kScanPlan.hpp`.
- `WMIScanState` stores the exact planned mask used by the START_SCAN command. Existing visited channel events update `visitedMask`; observed planned coverage is `visitedMask & plannedMask`.
- New IORegistry properties:
  - `Ath10kWMIScanPlannedMask`
  - `Ath10kWMIScanObservedPlannedMask`
  - `Ath10kWMIScanPlannedChannelCount`
  - `Ath10kWMIScanVisitedPlannedCount`
  - `Ath10kWMIScanCoveragePercent`
  - `Ath10kWMIScanCoverageComplete`
  - `Ath10kWMIScanCoverageStatus`
- Coverage status distinguishes not-started, pending, in-progress, complete, partial, failed, cancelled, no-legal-channels and not-planned.
- `Ath10kWMIScanSucceeded` remains independent from channel coverage. Legacy `Ath10kWMIScanAllChannelsObserved` retains its physical-channel-table meaning.
- Tests cover full/quick plans, 2.4/5 GHz split, active/passive filtering, planned/visited intersection, partial/complete coverage and failure/cancel/no-channel status.

## Verification

- `CXX=clang++ ATH10K_HOST_TEST_OPT=-O0 sh tests/run-review-fixes.sh`: PASS. An earlier full `-O1` attempt hit the 300-second execution limit after `control`; the complete suite was rerun and passed at `-O0`. Nine C++ ASan/UBSan targets, localization 4/4, Makefile dependencies 2/2, logging contract 2/2, scan coverage contract 3/3, and four DEBUG_LOG/DEBUG_LEVEL configurations passed. macOS Foundation/Security `app_ssid` skipped on Linux.
- Full Python discovery: 56 tests, 55 passed, 1 error due to the pre-existing missing `.github/workflows/ath10kmac-release.yml` (item 18). No workflow was fabricated and the test was not skipped or edited.
- `run-maintenance-tests.sh`: PM trace, station maintenance and CSA passed; the command hit the 300-second execution limit before the rest of the suite. No full maintenance-suite pass is claimed.
- Not run: full C++ suite, macOS Kext/App native build, Kext load/UUID check, real firmware scan coverage properties or hardware sleep/wake.

## Scope protections

No firmware, MacKernelSDK, regulatory database, Control ABI, driver version, BuildTag, CCMP Replay Protection or TX/RX data path changes. Item 11 remains deferred; item 18 awaits the original repository workflow.

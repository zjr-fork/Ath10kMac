# BootFix-B.3b — network-controller PM integration (experimental)

Baseline: BootFix-B.3a.1. ABI and CFBundleVersion remain 1.0.0; `Ath10kBuildTag` is `BootFix-B.3b`. No App, firmware, RF, WPA2, Info.plist or SDK changes.

## Evidence and scope

On macOS 15.8.3 (24H241, Darwin 24.6.0, xnu-11417.140.69.713.47~2, QCA9377), the B.3a.1 startup trace showed PM property present after super::start and before attach, `registerWithPolicyMaker(this)` returning `0xe00002c7` (unsupported), then the property disappearing after attach. A subsequent PMinit/join/register sequence did not restore it. Apple's public IONetworkController implementation initializes PM in start and calls PMstop when the policy-maker registration fails in prepare; see https://github.com/apple-oss-distributions/IONetworkingFamily/blob/main/IONetworkController.cpp . Public source is not a binary-level verification of the installed revision.

## Changes

- `registerWithPolicyMaker` registers the two-state table on the observed self policy maker, validates readiness/property, records actual request result, and does not wait on the network gate. No duplicate registration on success. Unexpected policy maker fails closed.
- Remove the duplicate PMinit/joinPMtree/registration from the deferred worker. Track the PM lifecycle established by the superclass. `Ath10kPMInitReturned` now denotes successful superclass start, not a second explicit PMinit.
- Attach interface without publishing it; after attach, check registration submission and PM property. Request state 1 with the existing `changePowerStateTo(1)` policy, wait on the deferred thread up to 250 x 20 ms, stop waiting on power block/inactive/missing property. Actual elapsed time can exceed 5 s due to scheduling. The arming gate checks PM property/current state again before and after arming. Publish interface only on successful arming with no observed power block. Initial diagnostic result properties default to NotReady, not success.
- Retain Priority Root registration after network preparation, independent General Root and provider observers. Actual `setPowerState` accepts only self and ordinals 0/1. Initial ON is handled by the existing power-event path without resetting the target. OFF uses existing gated stop path. Quarantine during suspend is now a failed event (bounded failure ACK timeout), not a successful acknowledgement.
- Stop/free attempt gated hardware quiescence and bus-master disable before explicit PMstop. Already suspended/restart-required paths do not repeat PCI config/MMIO; unknown completed state quarantines instead of ordinary reset. PMstop drains driver callbacks before runtime event-source release; the superclass also calls PMstop as part of its own stop (idempotent framework cleanup). No direct restoration of old PCI command/bus master after PMstop. Failed checks retain DMA mappings and suppress driver-initiated rematch. The existing reset/readback criteria are not proof of all outstanding PCI transactions completing.
- Preserve first SetStateEnter/Return and new InitialOnSample (event 26) in startup history. `Ath10kPMInitialOnConfirmed` is a historical startup sample, not a live ON indicator. `Ath10kPMCurrentState` is sampled, not continuously updated. `Ath10kPowerDriverRegistered` denotes request submission, not completion. `Ath10kPMTeardownSafe` means local legacy teardown checks passed, not hardware-certified DMA safety.

## First hardware test — startup only

1. Save work, keep a known-bootable B.2 or B.3a.1 EFI rollback and another network path. Build `make clean && make -j2 kext` on macOS. Replace only the kext; no App rebuild needed.
2. Reboot, wait for the deferred firmware probe to finish (previously about 32 s uptime), then `python3 scripts/pm-trace.py | tee pm-before-B3b.txt`.
3. Expect BuildTag B.3b, PolicyMakerReturn success, AfterNetworkAttach property-self=True, InitialOnSample self-state=1, PMInitialOnConfirmed=Yes, PMPropertyPresent=Yes, PMCurrentState=1, RuntimeArmingResult=0, WMIRuntimeActive=Yes, DMAQuarantine=No. Record any SetStateEnter/Return; an initial callback count is implementation-dependent, so do not infer failure from zero alone if completed state is confirmed.
4. Check `ioreg -r -c Ath10kPCIDevice -l -w0 | grep -E 'IOPowerManagement|Ath10kPMInitialOnConfirmed|Ath10kBuildTag|Ath10kRuntimeArmingResult|Ath10kWMIRuntimeActive|Ath10kDMAQuarantine'`. Verify normal Wi-Fi scan, connection and traffic on the intended interface. Send full trace, including startup history, even on failure.
5. Do NOT deliberately sleep, unload, force rematch or run repeated power tests yet. If boot hangs/panics or quarantine appears, use the saved EFI to reboot into baseline; do not try to clear the latch or force reload.

## Remaining blockers

Linux host tests and Mach-O object compilation are not native kext linking/loading or hardware validation. Actual IOKit scheduling, Priority Root notification delivery, sleep/wake, stop/free and rematch remain unverified. Firmware probe and TX/RX allocation still precede complete PM registration; early sleep/cancellation and multi-source event ordering require a separate lifecycle change. Existing failure ACK is bounded and does not veto forced sleep; no asynchronous completion redesign here. Unknown-power quarantine avoids direct MMIO but cannot prove DMA has stopped; reboot is required. Cross-instance quarantine persistence and platform DMA fencing, including outstanding transaction proof, remain open. No security/DFS fixes in this release.

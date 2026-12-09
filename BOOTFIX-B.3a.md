# BootFix-B.3a — PM observation / 电源诊断候选版

Base: original BootFix-B.2 ZIP. Build tag B.3a, bundle version 1.0.0, control ABI 1. No App, firmware, regulatory policy, EFI or PCI power state table changes.

## 真机依据 / Evidence

User supplied macOS 15.8.3 (24H241), Darwin 24.6.0, XNU 11417.140.69.713.47~2, x86_64, QCA9377. Boot 2026-12-09 22:47:11 +0800; Normal Sleep 22:54:53 to 23:07:24 (751 s). B.2 loaded and Runtime Prepared/Active Yes, arming result 0. After wake the current instance reported SleepCount=0, WakeCount=0, RawNotificationCount=1 (initial capability sync), device ON/OFF counts zero. App wake scan completed with 35 BSS and link=0. IOPower tree contains the Ath10k service below the PCI provider; standard IOPowerManagement property was not printed for the Ath10k service, but present on PCI ancestors. The old instance identity before sleep was not recorded. Reassociation, actual DMA drain and the cause of missing callbacks remain unproven.

## Scope and design

- Before/after superclass start, network attach, PMinit, joinPMtree; record registerPowerDriver and initial request results. One extra snapshot roughly 1 second after runtime service begins. `Ath10kPMInitReturned` means the void method returned, not proof that IOKit completed registration. `Ath10kPMPropertyPresent` means copyProperty returned an object, not proof it can be serialized by ioreg. `Ath10kPMCurrentState` and `Ath10kPMProviderState` are sampled completed IOKit ordinals, not PCI D-states. 0xffffffff means unknown. `Ath10kPMSnapshotEvent` identifies the last sample, not a live read. No polling after the one delayed sample.
- Override `registerWithPolicyMaker` only to record call/return and delegate to IOEthernetController. No extra power registration or state request. The native network-family dispatch behavior still needs hardware verification.
- Add an optional general Root Domain observer and separate provider interested IOService (not the main driver, so it cannot replace an existing superclass interest). Start observation after BAR setup, before service publication; deregister synchronously before original PMstop and PCI teardown. Provider registration return is capability flags, not success. `Ath10kPMProviderInterestRequested` means the call was issued. General observer does not change notification arguments or issue an extra ACK; XNU initializes synchronous kernel response time to zero. Provider callbacks return implied ACK for the observation only, not hardware quiescence.
- Existing priority root and setPowerState paths still control hardware exactly as in B.2; add raw trace entries. No additional hardware gate, no MMIO/DMA access by observers, no new workloop or timer. Diagnostic locks, allocations and logging can nevertheless change timing; this is an experimental build.
- Ring: 32 fixed records, each 32 bytes, oldest-first exported as OSData. Per-instance sequence and cumulative counts; uptime milliseconds exclude time asleep. `Ath10kPMDriverGeneration` is registry entry ID, valid within a boot. On stop, copy the most recent instance history to PCI provider (`Ath10kPMPrevious*`); only last stopped instance retained, lost if provider is destroyed or machine reboots. `*HistoryPublished` is the most recent publication result; if false, history can be stale. No credentials, packet data, pointers or SSIDs recorded. If lock allocation fails, `Ath10kPMTraceAvailable=No`, diagnostics skipped, B.2 hardware path remains.

## Build / install

On macOS, in this project directory:

```sh
make clean
make -j2 kext
```

Output `build/out/Ath10kMac.kext`. Back up B.2 EFI first; use the same known-working EFI and App. Replace only the kext, reboot. Bundle version is unchanged; verify `Ath10kBuildTag=BootFix-B.3a` before testing. Do not load over a running old instance.

## One controlled sleep test

Save work. First verify normal scan/connect, then capture before-sleep diagnostics:

```sh
python3 scripts/pm-trace.py | tee pm-before.txt
```

If boot/runtime is abnormal or DMAQuarantine=Yes, stop testing and revert. If normal and you accept the remaining B.2 DMA risk, perform at most one controlled sleep (`sudo pmset sleepnow`), wake manually, wait for App recovery, and capture:

```sh
python3 scripts/pm-trace.py | tee pm-after.txt
pmset -g log | grep -E 'Entering Sleep state|Wake from|DarkWake from' | tail -n 8
sudo log show --last 30m --info --style compact --predicate 'eventMessage CONTAINS[c] "Ath10kMac: PMTRACE" OR eventMessage CONTAINS[c] "Ath10kMac: POWER" OR eventMessage CONTAINS[c] "Ath10kConnectivity: wake" OR eventMessage CONTAINS[c] "Ath10kConnectivity: BootFix"'
```

Send before/after and log, plus whether Wi-Fi reconnected without intervention. No repeated stress tests yet. If Python unavailable, `ioreg -p IOService -l -w0 | grep -E '"Ath10k(PM|Power|Recovery|BuildTag|DMAQuarantine|WMIRuntime|RuntimeArming)'` preserves raw history.

Interpretation: same registry ID + no raw callbacks confirms no observed callback for that instance, not proof the system never sent one. Different ID: examine previous history. GeneralRoot only: investigate priority filtering/lifetime. ProviderWill/Did without SetState: investigate network PM registration. PM property present in kernel but absent from ioreg: investigate serialization. PolicyMakerEnter/Return shows the real call and superclass result. Provider flags and sampled states are not DMA safety evidence.

## Trace wire fields

`<Q6I`: uptimeMs, sequence, event, a, b, c, reserved=0. Event IDs defined in `Ath10kPMTrace.hpp`, decoded by `scripts/pm-trace.py`. Snapshot a bit0=self property, bit1=provider property; b/c=ordinals. PriorityRoot/GeneralRoot a=message ID, b=argument size; PriorityCapability a=flags, b=from, c=to. ProviderWill/Did a=ordinal, b=capability flags. SetStateEnter a=ordinal, b=policy object is self; SetStateReturn a=ordinal, b=result. PolicyMakerEnter a=policy object is self, b=non-null; PolicyMakerReturn a=result. Registration and deregistration events a=result or flags as appropriate.

## Validation / limitations

See BOOTFIX-B.3a-test-results.txt. Linux host mocks and Mach-O object compilation are not native linking/loading or actual PM/DMA validation. Full host suites are not rerun for this candidate. B.3b will be based on the captured evidence, not on a presumed root cause. B.2 remains the rollback baseline; known DMA quarantine, WPA2 downgrade and DFS issues remain open.

References (public base XNU, not exact running suffix):
- https://github.com/apple-oss-distributions/xnu/blob/xnu-11417.140.69/iokit/Kernel/IOServicePM.cpp
- https://github.com/apple-oss-distributions/xnu/blob/xnu-11417.140.69/iokit/Kernel/IOPMrootDomain.cpp
- MacKernelSDK/Headers/IOKit/IOService.h, network/IONetworkController.h, pwr_mgt/RootDomain.h

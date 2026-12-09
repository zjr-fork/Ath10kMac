# BootFix-B.1 — PCI power-plane registration and diagnostics

Base: BootFix-B (first real-machine automatic wake reconnect succeeded). The observed capability notification `from=0,to=15,flags=0` is consistent with initial registration, not a sleep transition. No proof of kernel quiescence was obtained. This is a candidate fix, not a verified sleep/DMA solution.

## Changes
- Keep PM registration in the deferred initialization phase. Join the PCI provider's power tree after PMinit and before registerPowerDriver, following Apple's IOKit Fundamentals power-management example. Use the documented state version and advertise kIOPMPowerOn as both input and output for the usable state, as in Apple's Ethernet controller example. OFF remains zero. Record registration and initial state request results; fail runtime initialization if the initial state request returns an error.
- Runtime arming rejects a pending atomic power block. The existing gated DMA isolation and IRQ shutdown sequence is unchanged. No new root notification or fallback callback was added; never manufacture a sleep event from a display or App wake.
- Separately count successfully dispatched device OFF/ON events (counts include duplicates and initial ON; they are not sleep cycles). Report last requested device ordinal and return code, even on failure. Raw root notification count remains independent. Store the last root message ID as an unsigned 64-bit value to avoid sign extension.
- Preserve the old instance's device ON/OFF counters and power status on the PCI provider when restart is needed. Save the latest failed event and return code on the provider. These are snapshots retained across rematch while that provider survives, not lifetime cumulative counters. Ready phase may be overwritten by rematching; the separate recovery power status remains. No change to the control ABI, firmware, EFI, WPA2, VHT or App source.
- Traditional PM ACK failure timeouts remain unchanged; no asynchronous ACK is introduced or claimed. This candidate does not prove the root-domain filtering cause or successful quiescence on the user's macOS build.

References: Apple IOKit Fundamentals, Managing Power (https://developer.apple.com/library/archive/documentation/DeviceDrivers/Conceptual/IOKitFundamentals/PowerMgmt/PowerMgmt.html); I/O Kit Family Reference Ethernet power state example (https://developer.apple.com/library/archive/documentation/DeviceDrivers/Conceptual/IOKitFundamentals/Families_Ref/Families_Ref.html).

## Build and rollback
On macOS run `make clean && make -j2 kext`. Use the known-good EFI and replace only `build/out/Ath10kMac.kext`; keep the working BootFix-B EFI as rollback. Continue to use the existing BootFix-B App (unchanged).

## Host verification
34 Python tests, UserClient access script, and seven focused ASan/UBSan C++ suites (power, wmi_runtime, recovery, control, runtime_irq, runtime_power, reset_sequence) passed. Five macOS 11 x86_64 Mach-O object files cross-compiled with the 4096-byte frame limit. PM registration source-order test is not an IOKit execution test. No native Kext link or real hardware validation; full C++ suite not rerun. Known baseline TIM/DTIM assertion not addressed.

## Real-machine check
Before sleep and after wake (without manual scan), collect:
```
sysctl kern.boottime
ioreg -r -c Ath10kPCIDevice -l -w0 | grep -E '"(IOPowerManagement|Ath10k(BuildTag|Power.*|RuntimeActive|RuntimeIRQArmed|ConnectionState|ConnectionError|DMAQuarantine))"'
ioreg -lw0 -p IOService | grep -E '"Ath10kRecovery(SleepCount|WakeCount|Device.*Events|Power.*|Phase|Detail)"'
pmset -g log | grep -E 'Entering Sleep state|Wake from|DarkWake from|Kernel Client Acks' | tail -n 20
route -n get default
ping -c 3 -S "$(ipconfig getifaddr en2)" 192.168.1.1
```
Check build tag, registration result=0, initial state request result=0, and actual membership in the IOPower plane with `ioreg -p IOPower -w0 | grep -i -C 4 'QCA9377\|Ath10k'`. Compare snapshots, not absolute counters. A successful ping verifies local gateway access, not DMA quiescence. If neither root nor device callbacks increase on confirmed sleep, keep investigating rather than weakening safety. Stop and roll back if boot hangs, panic occurs or DMA quarantine is reported.

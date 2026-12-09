# BootFix-A.1

BootFix-A.1 is a diagnostics and counter-accuracy follow-up to the hardware-validated BootFix-A baseline.

## Scope

This update intentionally does not change PCIe bring-up order, DMA ownership, IRQ masking/unmasking behavior, power-state transitions, firmware loading, WPA2, or network packet acceptance.

### Runtime IRQ diagnostics

- Publish the live runtime IRQ handoff state from `publishWMIRuntimeProperties()`.
- Add `Ath10kBootstrapIRQEnabled` to distinguish the bootstrap IOPCI handler from the runtime filter event source.
- Add `Ath10kRuntimeIRQEventSourcePresent`, `Ath10kRuntimeIRQArmed`, `Ath10kRuntimeIRQMaskFailed`, and `Ath10kRuntimeIRQMode`.
- Refresh `Ath10kRuntimeInterruptsEnabled`, `Ath10kRuntimeStatus`, `Ath10kRuntimeActive` and the legacy bootstrap IRQ field from the live publisher. Report MSI, INTx or polling mode accurately; this describes configured workers, not instantaneous hardware masking.

### RX discard accounting

- HTT RX_PADDR / RX_FRAG discard flag is represented internally as status 8.
- Count status 8 as `FirmwareDiscard` only for PADDR/FRAG descriptor-flag sources; RX_IND status 8 remains in the generic status counter. Expose `Ath10kRxDropFirmwareDiscard`.
- Preserve the aggregate `Ath10kDataRxDropped` total; this is a classification improvement, not a change to delivery behavior.

### VHT diagnostics

- Split the generic VHT Basic MCS rejection reason into specific AP/local stream or MCS reasons.
- Expose `Ath10kAPVHTBasicRequiredNSS`.
- A one-chain device still rejects a Basic MCS requirement that needs two spatial streams; no capability is falsely advertised.

### TX backpressure diagnostics

- Separate queue-full stalls from other non-management/non-firmware blockers.
- Preserve existing counters and add `Ath10kDataTxStallOther`.
- No queue capacity or watchdog threshold changes.

## Validation

- Python unit tests: 30 passed.
- C++ ASan/UBSan tests passed (10 groups): RX pipeline, RX rate, connection, TX watchdog, network RX integration, WMI runtime, runtime IRQ, RX setup, power and reset sequence.
- All five C++ driver translation units cross-compiled to x86_64 Mach-O objects with the 4096-byte stack frame limit.
- Full regression suite was not rerun. The known BootFix-A station-maintenance TIM/DTIM assertion is outside this change.
- Full macOS Kext link and real-hardware sleep/wake validation have not been performed in this environment.

## Deployment

Build this source on macOS using the project's normal Xcode/MacKernelSDK toolchain. Replace only `Ath10kMac.kext` in the known-good EFI for a controlled test. Keep the BootFix-A Kext and EFI as rollback copies.

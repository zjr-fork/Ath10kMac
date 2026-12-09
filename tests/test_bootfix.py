"""Source-order regressions; hardware concurrency is covered only on a real Mac."""
import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parents[1] / 'src/kext/Ath10kPCIDevice.cpp').read_text()

class BootFixTests(unittest.TestCase):
    def test_deferred_power_checks_precede_dma_operations(self):
        body = SOURCE.split('void Ath10kPCIDevice::runDeferredProbe()\n{', 1)[1].split('void Ath10kPCIDevice::cancelDeferredProbe()', 1)[0]
        mapper = body.index('if (prepareDeviceDMAMapper())')
        rings = body.index('if (allocateCERings())')
        self.assertLess(body.index('if (powerIOBlocked())'), mapper)
        self.assertIn('if (powerIOBlocked())', body[mapper:rings])
        self.assertIn('return;', body[:mapper])
        self.assertIn('return;', body[mapper:rings])
        self.assertIn('if (targetReady && !powerIOBlocked() && !_dmaQuarantine && !_runtimeActive)\n                runDMATest();', body)

    def test_target_check_precedes_state_clear(self):
        body = SOURCE.split('bool Ath10kPCIDevice::probeTarget()\n{', 1)[1].split('void Ath10kPCIDevice::clearCEState(', 1)[0]
        self.assertLess(body.index('if (powerIOBlocked())'), body.index('clearTargetProbeState();'))
        self.assertIn('return false;', body[:body.index('clearTargetProbeState();')])

    def test_build_tag_is_visible_without_abi_version_change(self):
        self.assertIn('setProperty("Ath10kBuildTag", "BootFix-B.1")', SOURCE)
        self.assertIn('start v1.0.0 (BootFix-B.1;', SOURCE)

    def test_pm_tree_and_registration_order(self):
        body = SOURCE.split('if (_wmiLive.active && _wmiWorkLoop) {', 1)[1].split('if (_wmiLive.active && !_dmaQuarantine)', 1)[0]
        self.assertLess(body.index('PMinit();'), body.index('_pci->joinPMtree(this);'))
        self.assertLess(body.index('_pci->joinPMtree(this);'), body.index('registerPowerDriver(this, states, 2)'))
        self.assertIn('kIOPMDeviceUsable,kIOPMPowerOn,kIOPMPowerOn', body)
        self.assertIn('if(requested!=kIOReturnSuccess)', body)
        self.assertIn('powerIOBlocked()) return kIOReturnNotReady;', SOURCE)

    def test_runtime_irq_handoff_state_is_published(self):
        self.assertIn('setProperty("Ath10kBootstrapIRQEnabled",_irqEnabled)', SOURCE)
        self.assertIn('setProperty("Ath10kRuntimeIRQArmed",_runtimeIRQArmed)', SOURCE)
        self.assertIn('setProperty("Ath10kRuntimeInterruptsEnabled",_runtimeInterruptsEnabled)', SOURCE)
        self.assertIn('setProperty("Ath10kRuntimeIRQMaskFailed",_runtimeIRQLock && runtimeIRQMaskFailure())', SOURCE)

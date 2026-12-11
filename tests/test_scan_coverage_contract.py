import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WMI = (ROOT / "src/kext/Ath10kWMI.hpp").read_text(encoding="utf-8")
PLAN = (ROOT / "src/kext/Ath10kScanPlan.hpp").read_text(encoding="utf-8")
DEVICE = (ROOT / "src/kext/Ath10kPCIDevice.cpp").read_text(encoding="utf-8")


class ScanCoverageContractTests(unittest.TestCase):
    def test_plan_mask_uses_same_regulatory_mode_and_band_filter(self):
        self.assertIn("regulatoryScanMaskForModeBand", PLAN)
        self.assertIn("regulatoryScanChannelForModeBand(p,kWMIScanPlan[i].channel,fast,band,active)", PLAN)
        self.assertIn("state.plannedMask=Ath10k::regulatoryScanMaskForModeBand", DEVICE)

    def test_coverage_properties_are_distinct_from_scan_success(self):
        for name in (
            "Ath10kWMIScanPlannedMask", "Ath10kWMIScanObservedPlannedMask",
            "Ath10kWMIScanPlannedChannelCount", "Ath10kWMIScanVisitedPlannedCount",
            "Ath10kWMIScanCoveragePercent", "Ath10kWMIScanCoverageComplete",
            "Ath10kWMIScanCoverageStatus",
        ):
            self.assertIn(f'setProperty("{name}"', DEVICE)
        self.assertIn('setProperty("Ath10kWMIScanSucceeded",_wmiScan.completed && !_wmiScan.failed && !_wmiScan.cancelRequested)', DEVICE)
        self.assertIn('setProperty("Ath10kWMIScanCoverageComplete",Ath10k::wmiScanCoverageComplete', DEVICE)
        self.assertIn('if (scanType==8) scanNext.visitedMask|=1ULL<<wmiScanFrequencyIndex(scanFreq);', WMI)

    def test_coverage_status_distinguishes_partial_failed_and_cancelled(self):
        for status in ('not-started', 'pending', 'in-progress', 'failed', 'cancelled', 'complete', 'partial', 'no-legal-channels', 'not-planned'):
            self.assertIn(f'"{status}"', WMI)


if __name__ == "__main__":
    unittest.main()

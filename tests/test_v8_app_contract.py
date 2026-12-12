from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / 'app/Main.mm').read_text()

class V8AppContract(unittest.TestCase):
    def test_list_labels_do_not_print_security_classification(self):
        menu = APP.split('-(void)rebuildStatusMenu {', 1)[1].split('-(void)connectSavedNetwork:', 1)[0]
        load = APP.split('-(void)loadNetworks {', 1)[1].split('-(void)connect:', 1)[0]
        self.assertNotIn('securityForRow:', menu)
        self.assertNotIn('securityForRow:', load)
        self.assertIn('SSIDNetworkIdentity', load)
        self.assertIn('matchesSavedSecurity', load)
        self.assertIn('usableSecurity(security)', menu)
        self.assertIn('networkDisplayName:', menu)
        self.assertIn('networkDisplayName:', load)

    def test_rates_opt_in_and_driver_specific(self):
        sample = APP.split('-(void)sampleTrafficRateForStatus:(const AthControl::Response &)status {', 1)[1].split('-(void)toggleTrafficRate:', 1)[0]
        self.assertIn('NSControlStateValueOn', sample)
        self.assertIn('IORegistryEntryIDMatching(gen)', sample)
        self.assertIn('IORegistryEntryGetRegistryEntryID(service,&_trafficServiceID)', APP)
        self.assertIn('uint64_t gen=_trafficServiceID', sample)
        self.assertIn('IORegistryEntryGetRegistryEntryID(service,&actual)', sample)
        self.assertIn('actual!=gen', sample)
        self.assertIn('IOObjectRelease(service)', sample)
        self.assertIn('Ath10kDataRxBytes', sample)
        self.assertNotIn('Ath10kDataTxBytes', sample)
        self.assertIn('now-_lastTrafficSampleAt<1.0', sample)
        self.assertIn('boolForKey:kShowTrafficRate', APP)
        self.assertIn('forKey:kShowTrafficRate', APP)
        self.assertNotIn('↑ %@  ↓ %@', APP)
        self.assertIn('TrafficStatusImage(image,down)', APP)
        self.assertIn('DownloadRateText(_trafficRate.down)', APP)
        self.assertNotIn('_trafficRate.up', APP)
        self.assertNotIn('Upload:', APP)
        self.assertNotIn('upload', APP.lower())
        self.assertIn('Show Wi-Fi download speed in menu bar', APP)
        self.assertIn('V8.2-app', (ROOT / 'scripts/build-connectivity.sh').read_text())
        self.assertIn('%.1f KB/s', APP)
        self.assertNotIn('%.0f B/s', APP)

    def test_single_line_download_template_and_sampler_ownership(self):
        render = APP.split('-(void)updateStatusIcon {', 1)[1].split('-(void)updateMenuProgress:', 1)[0]
        sample = APP.split('-(void)sampleTrafficRateForStatus:(const AthControl::Response &)status {', 1)[1].split('-(void)toggleTrafficRate:', 1)[0]
        drawing = APP.split('static NSImage *TrafficStatusImage(', 1)[1].split('static const CGFloat kPanelWidth', 1)[0]
        self.assertIn('2.0) withAttributes', drawing)
        self.assertNotIn('11.0) withAttributes', drawing)
        self.assertIn('setTemplate:YES', drawing)
        self.assertIn('button.imagePosition=NSImageOnly', render)
        self.assertIn('button.image=display', render)
        self.assertNotIn('resetTrafficRate', render)
        self.assertNotIn('_menuShowsConnected', sample)
        self.assertNotIn('_session', sample)
        self.assertIn('status.flags&4u', sample)
        self.assertIn('counter-read-failed', sample)
        self.assertIn('sample-ready', sample)

    def test_cancel_is_asynchronous_and_partial_scan_never_autoconnects(self):
        refresh = APP.split('-(void)refresh:(id)sender {', 1)[1].split('-(void)autoScanForPanel {', 1)[0]
        self.assertIn('stop.index=1', refresh)
        self.assertIn('AthControl::Scan request:&stop', refresh)
        self.assertIn('_scanCancelRequested=YES', refresh)
        cancel = refresh.split('stop.index=1',1)[1].split('AthControl::Response st{};',1)[0]
        self.assertNotIn('_scanInProgress=NO', cancel)
        load = APP.split('-(void)loadNetworks {', 1)[1].split('-(void)connect:', 1)[0]
        self.assertLess(load.index('AthApp::scanCancelled(info)'), load.index('SSIDNetworkIdentity'))
        self.assertLess(load.index('if(cancelled||'), load.index('if(!_manualDisconnect&&!_autoConnectAttempted'))
        self.assertIn('if(status.flags&2){_scanInProgress=NO;[self loadNetworks];return;}', APP)
        self.assertIn('driver-cancelled=%u failed=%u', load)

    def test_new_logs_have_no_credentials_or_ssid(self):
        for event in ('connect-request', 'disconnect-request', 'disconnect-complete', 'link-authorized',
                      'restart-request', 'keychain-update', 'keychain-add', 'keychain-delete', 'auto-reconnect-start'):
            lines = [line for line in APP.splitlines() if '[connection] '+event in line]
            self.assertTrue(lines, event)
            for line in lines:
                log = line.split('NSLog(',1)[1].split(');',1)[0]
                self.assertNotIn('password', log.lower())
                self.assertNotIn('ssid', log.lower())

if __name__ == '__main__': unittest.main()

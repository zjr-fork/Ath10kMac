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
        self.assertIn('BOOL show=_showTrafficRate.state==NSControlStateValueOn&&_wifiEnabledKnown&&_wifiEnabled', APP)
        self.assertIn('_wifiNetworkAvailable&&_trafficLinkUp', APP)
        self.assertNotIn('_trafficRate.up', APP)
        self.assertNotIn('Upload:', APP)
        self.assertNotIn('upload', APP.lower())
        self.assertIn('Show Wi-Fi download speed in menu bar', APP)
        self.assertIn('V8.5-app', (ROOT / 'scripts/build-connectivity.sh').read_text())
        self.assertIn('%.1f K/s', APP)
        self.assertIn('%.1f M/s', APP)
        self.assertIn('%.1f G/s', APP)
        self.assertNotIn('%.1f KB/s', APP)
        self.assertNotIn('%.1f MB/s', APP)
        self.assertNotIn('%.1f GB/s', APP)
        self.assertNotIn('%.0f B/s', APP)
        formatter = APP.split('static NSString *DownloadRateText(double bytes){', 1)[1].split('// One compact line beside the Wi-Fi icon', 1)[0]
        self.assertIn('bytes>=1000000000.0', formatter)
        self.assertIn('bytes>=1000000.0', formatter)
        self.assertIn('bytes/1000.0', formatter)

    def test_single_line_download_template_and_sampler_ownership(self):
        render = APP.split('-(void)updateStatusIcon {', 1)[1].split('-(void)updateMenuProgress:', 1)[0]
        sample = APP.split('-(void)sampleTrafficRateForStatus:(const AthControl::Response &)status {', 1)[1].split('-(void)toggleTrafficRate:', 1)[0]
        drawing = APP.split('static NSImage *TrafficStatusImage(', 1)[1].split('static const CGFloat kPanelWidth', 1)[0]
        self.assertIn('font=[NSFont monospacedDigitSystemFontOfSize:12', drawing)
        self.assertIn('CGFloat textY=(height-textHeight)/2.0', drawing)
        self.assertNotIn('↓', drawing)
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


    def test_status_item_click_area_has_no_extra_horizontal_padding(self):
        render = APP.split('-(void)updateStatusIcon {', 1)[1].split('-(void)updateMenuProgress:', 1)[0]
        # When the rate label is visible, the allocated clickable width must
        # match the composed image exactly instead of adding 8 pt of padding.
        self.assertIn('_statusItem.length=show?display.size.width:NSSquareStatusItemLength', render)
        self.assertNotIn('display.size.width+8', render)

    def test_status_bar_wifi_icon_is_14pt_and_rate_has_no_arrow(self):
        render = APP.split('-(void)updateStatusIcon {', 1)[1].split('-(void)updateMenuProgress:', 1)[0]
        drawing = APP.split('static NSImage *TrafficStatusImage(', 1)[1].split('static const CGFloat kPanelWidth', 1)[0]
        self.assertIn('WiFiStateImage(symbol,value,14)', render)
        self.assertIn('WiFiStateImage(@"wifi",value,14)', render)
        self.assertIn('monospacedDigitSystemFontOfSize:12', drawing)
        self.assertIn('NSString *text=down?:@"—"', drawing)
        self.assertNotIn('↓', drawing)
        self.assertIn('wifi.size.width', drawing)
        self.assertIn('wifi.size.width>0)?wifi.size.width:14.0', drawing)
        self.assertIn('wifi.size.height>0)?wifi.size.height:14.0', drawing)
        self.assertIn('[wifi drawInRect:', drawing)
        self.assertIn('const CGFloat gap=4,height=20', drawing)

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

    def test_status_icon_has_no_unused_connecting_flag(self):
        render = APP.split('-(void)updateStatusIcon {', 1)[1].split('-(void)updateMenuProgress:', 1)[0]
        # Keep -Wall -Wextra -Werror clean: this state was superseded by `animating`.
        self.assertNotIn('BOOL connecting=', render)

    def test_native_style_ath10k_wifi_menu_control(self):
        menu = APP.split('-(void)rebuildStatusMenu {', 1)[1].split('-(void)connectSavedNetwork:', 1)[0]
        toggle = APP.split('-(void)toggleWiFiEnabled:(id)sender {', 1)[1].split('-(void)updateStatusIcon {', 1)[0]
        icon = APP.split('-(void)updateStatusIcon {', 1)[1].split('-(void)updateMenuProgress:', 1)[0]
        self.assertIn('AthControl::WiFiEnabled request:&request', toggle)
        self.assertIn('BOOL enabled=fromSwitch?((NSSwitch *)sender).state==NSControlStateValueOn:!_wifiEnabled', toggle)
        self.assertIn('request.index=enabled?1u:0u', toggle)
        self.assertIn('CFSTR("Ath10kWiFiEnabled")', APP)
        self.assertIn('IORegistryEntryGetRegistryEntryID(service,&actual)', APP)
        self.assertIn('actual==_trafficServiceID', APP)
        self.assertIn('NSSwitch', APP)
        self.assertIn('controlSize=NSControlSizeRegular', APP)
        self.assertIn('_toggle.target=target;_toggle.action=action', APP)
        self.assertIn('L(@"Wi-Fi")', APP)
        self.assertIn('L(@"Wi-Fi: On")', APP)
        self.assertIn('L(@"Wi-Fi: Off")', APP)
        self.assertIn('L(@"Turn Wi-Fi Off")', APP)
        self.assertIn('L(@"Turn Wi-Fi On")', APP)
        self.assertIn('menu.autoenablesItems=NO', menu)
        self.assertIn('WiFiToggleMenuRowView alloc] initWithEnabled:', menu)
        self.assertIn('action:@selector(toggleWiFiEnabled:)', menu)
        self.assertIn('BOOL fromSwitch=[sender isKindOfClass:NSSwitch.class]', toggle)
        self.assertIn('if(fromSwitch)[_statusMenu cancelTracking]', toggle)
        self.assertIn('wifi.slash', icon)
        self.assertIn('if(_wifiEnabledKnown&&_wifiEnabled&&_wifiRuntimeActive&&_wifiNetworkAvailable)', menu)
        self.assertNotIn('_wifiStateMenuItem', APP)
        self.assertNotIn('Enable Ath10k Wi-Fi', APP)
        self.assertNotIn('_wifiEnabledButton', APP)
        self.assertIn('V8.5-app', (ROOT / 'scripts/build-connectivity.sh').read_text())

    def test_wifi_toggle_row_matches_native_switch_reference_layout(self):
        view = APP.split('@implementation WiFiToggleMenuRowView', 1)[1].split('@end', 1)[0]
        self.assertIn('NSMakeRect(0,0,width,33)', APP)
        self.assertIn('labelWithString:L(@"Wi-Fi")', view)
        self.assertIn('systemFontOfSize:14 weight:NSFontWeightSemibold', view)
        self.assertIn('const CGFloat inset=kWiFiToggleRowHorizontalInset', view)
        self.assertIn('width-inset-switchSize.width-inset-gap', view)
        self.assertIn('width-inset-switchSize.width', view)
        self.assertNotIn('NSMakeRect(0,0,width,44)', APP)
        self.assertIn('NSControlSizeRegular', view)

    def test_wifi_toggle_row_aligns_with_saved_networks_native_separator(self):
        # AppKit's existing separator alignment was refined to a 12 pt horizontal inset;
        # anchor the label and switch to those same visible endpoints.
        view = APP.split('@implementation WiFiToggleMenuRowView', 1)[1].split('@end', 1)[0]
        menu = APP.split('-(void)rebuildStatusMenu {', 1)[1].split('-(void)connectSavedNetwork:', 1)[0]
        self.assertIn('kWiFiToggleRowHorizontalInset=12.0', APP)
        self.assertIn('const CGFloat inset=kWiFiToggleRowHorizontalInset', view)
        self.assertIn('NSMakeRect(inset,floor((height-20)/2)', view)
        self.assertIn('width-inset-switchSize.width-inset-gap', view)
        self.assertIn('width-inset-switchSize.width', view)
        self.assertIn('native separator edges above Saved Networks', view)
        self.assertNotIn('WiFiToggleMenuSeparatorView', APP)
        self.assertNotIn('wifiDivider', APP)
        self.assertNotIn('_menuHeading', APP)
        self.assertNotIn('Connected to %@', menu)
        self.assertNotIn('Connecting to %@', menu)
        toggle_add = menu.index('[menu addItem:_wifiToggleMenuItem];')
        saved_divider = menu.index('[menu addItem:NSMenuItem.separatorItem];', toggle_add)
        self.assertLess(toggle_add, saved_divider)
        self.assertNotIn('Connected to', menu[toggle_add:saved_divider])
        self.assertNotIn('WiFiToggleMenuSeparatorView', menu)

    def test_nearby_networks_heading_visible_text_aligns_with_existing_separators(self):
        menu = APP.split('-(void)rebuildStatusMenu {', 1)[1].split('-(void)connectSavedNetwork:', 1)[0]
        heading = menu.split('NSTextField *headingLabel=[NSTextField labelWithString:L(@"Nearby Networks")];', 1)[1].split('[headingView addSubview:headingLabel];', 1)[0]
        # In the supplied first-scan screenshot, the label's visible glyph
        # begins about 3 pt inside its NSTextField frame. Offset only the
        # frame so rendered text aligns with the existing native separator.
        self.assertIn('kNearbyNetworksHeadingFrameInset=11.0', APP)
        self.assertIn('headingLabel.frame=NSMakeRect(kNearbyNetworksHeadingFrameInset,2,', heading)
        self.assertIn('[menu addItem:NSMenuItem.separatorItem];', menu)
        self.assertNotIn('WiFiToggleMenuSeparatorView', APP)
        self.assertNotIn('wifiDivider', APP)

    def test_wifi_toggle_accessibility_follows_actual_driver_state(self):
        view = APP.split('@implementation WiFiToggleMenuRowView', 1)[1].split('@end', 1)[0]
        self.assertIn('_toggle.accessibilityLabel=L(@"Wi-Fi")', view)
        self.assertIn('_toggle.accessibilityValue=', view)
        self.assertIn('_toggle.accessibilityHelp=', view)
        self.assertIn('_toggle.state=(known&&enabled)?NSControlStateValueOn:NSControlStateValueOff', view)

    def test_native_style_wifi_control_is_not_system_interface_power(self):
        toggle = APP.split('-(void)toggleWiFiEnabled:(id)sender {', 1)[1].split('-(void)updateStatusIcon {', 1)[0]
        self.assertIn('AthControl::WiFiEnabled', toggle)
        self.assertNotIn('CWInterface', APP)
        self.assertNotIn('setPower:', APP)
        self.assertIn('macOS network-interface state is unchanged', APP)
        self.assertIn('_wifiRuntimeActive', APP)
        self.assertIn('BOOL canToggle=_wifiEnabledKnown && runtimeActive && !_wakeRecoveryPending && _driver!=0', APP)
        self.assertIn('_wifiToggleMenuItem.enabled=canToggle', APP)
        self.assertIn('_toggle.enabled=known&&controlEnabled', APP)


    def test_menu_network_rows_require_effective_interface_availability(self):
        menu = APP.split('-(void)rebuildStatusMenu {', 1)[1].split('-(void)connectSavedNetwork:', 1)[0]
        status = APP.split('-(void)tick:(NSTimer *)timer {', 1)[1].split('-(void)finishScan:', 1)[0]
        # Keep the saved-profile collection in the scope shared by saved and nearby rows.
        self.assertLess(menu.index('NSArray<NSData *> *profiles=[self savedNetworks]'),
                        menu.index('if(_wifiEnabledKnown&&_wifiEnabled&&_wifiRuntimeActive&&_wifiNetworkAvailable)'))
        self.assertIn('if(ssid && [profiles containsObject:ssid]', menu)
        self.assertIn('_wifiNetworkAvailable=(status.flags&1024u)!=0', status)
        self.assertIn('&&_wifiNetworkAvailable)', menu)
        self.assertIn('L(@"Wi-Fi is Off")', menu)
        self.assertIn('L(@"Enable the macOS network interface before scanning or connecting.")', menu)

    def test_wifi_off_immediately_clears_menu_state_and_controls(self):
        toggle = APP.split('-(void)toggleWiFiEnabled:(id)sender {', 1)[1].split('-(void)updateStatusIcon {', 1)[0]
        progress = APP.split('-(void)updateMenuProgress:', 1)[1].split('-(void)menuWillOpen:', 1)[0]
        self.assertIn('_wifiNetworkAvailable=NO', toggle)
        self.assertIn('_remember.enabled=NO', toggle)
        self.assertIn('[self updateStatusIcon];', progress)
        self.assertNotIn('_menuHeading', APP)
        self.assertNotIn('Connected to %@', progress)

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

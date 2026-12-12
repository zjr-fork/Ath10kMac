#!/bin/sh
# Standalone regression suite for review items 02, 03, 07, 12, 14, 15, 16, 20, 21 and V4 items 01, 04, 08, 09, 13; V5 items 05, 06; V6 item 10; V7 items 17, 19, 22, 23.
# Does not require firmware preparation or the GitHub release workflow.
set -eu
cd "$(dirname "$0")/.."
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
mkdir -p "$work/IOKit"
cp tests/mock_iolib.h "$work/IOKit/IOLib.h"
cat > "$work/IOKit/IOTypes.h" <<'TYPES'
#pragma once
#include <cstdint>
using UInt8=uint8_t;
using UInt16=uint16_t;
using UInt32=uint32_t;
using UInt64=uint64_t;
TYPES
python3 tests/extract-production.py "$work/driver_methods.inc"
for test in app_wire traffic_rate rx_pipeline wmi_scan network_rx control connection fix085 regulatory recovery; do
    "${CXX:-c++}" -std=c++17 "${ATH10K_HOST_TEST_OPT:--O1}" -Wall -Wextra -Werror -Wno-unused-function \
        -fsanitize=address,undefined -I"$work" -Isrc/kext "tests/test_$test.cpp" -o "$work/$test"
    ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 "$work/$test"
    echo "PASS $test (ASan/UBSan)"
done
python3 tests/test_app_localization.py
python3 tests/test_v8_app_contract.py
python3 tests/test_app_launcher_permissions.py
python3 -m unittest discover -s tests -p 'test_makefile_dependencies.py' -v
python3 -m unittest discover -s tests -p 'test_logging_contract.py' -v
python3 -m unittest discover -s tests -p 'test_scan_coverage_contract.py' -v
mkdir -p "$work/debug/IOKit"
cat > "$work/debug/IOKit/IOTypes.h" <<'TYPES'
#pragma once
#include <cstdint>
using UInt8=uint8_t;using UInt16=uint16_t;using UInt32=uint32_t;using UInt64=uint64_t;
TYPES
cat > "$work/debug/IOKit/IOLib.h" <<'IOKIT'
#pragma once
extern unsigned ath10kMockIOLogCalls;
inline void IOLog(const char *, ...) { ++ath10kMockIOLogCalls; }
IOKIT
for config in "0 2" "1 1" "1 2" "1 3"; do
    set -- $config
    "${CXX:-c++}" -std=c++17 -Wall -Wextra -Werror -DKERNEL -DATH10K_DEBUG_LOG="$1" -DATH10K_DEBUG_LEVEL="$2" \
        -I"$work/debug" -Isrc/kext tests/test_debug_log.cpp -o "$work/debug-log"
    "$work/debug-log"
done
echo 'PASS debug_log (disabled switch and Error/Warn/Info/Verbose level matrix)'
if [ "$(uname -s)" = Darwin ]; then
    xcrun clang++ -std=c++17 -fobjc-arc -Wall -Wextra -Werror -Wno-unused-function \
        tests/test_app_ssid.mm -framework Foundation -framework Security -o "$work/app_ssid"
    "$work/app_ssid"
    echo 'PASS app_ssid (Foundation / simulated Keychain results)'
else
    echo 'SKIP app_ssid: requires macOS Foundation and Security frameworks'
fi

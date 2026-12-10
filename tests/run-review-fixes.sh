#!/bin/sh
# Standalone regression suite for review items 02, 03, 07, 12, 14, 15, 16, 20, 21 and V4 items 01, 04, 08, 09, 13.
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
for test in app_wire rx_pipeline wmi_scan network_rx control connection fix085; do
    "${CXX:-c++}" -std=c++17 "${ATH10K_HOST_TEST_OPT:--O1}" -Wall -Wextra -Werror \
        -fsanitize=address,undefined -I"$work" -Isrc/kext "tests/test_$test.cpp" -o "$work/$test"
    ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 "$work/$test"
    echo "PASS $test (ASan/UBSan)"
done
python3 tests/test_app_localization.py
if [ "$(uname -s)" = Darwin ]; then
    xcrun clang++ -std=c++17 -fobjc-arc -Wall -Wextra -Werror \
        tests/test_app_ssid.mm -framework Foundation -framework Security -o "$work/app_ssid"
    "$work/app_ssid"
    echo 'PASS app_ssid (Foundation / simulated Keychain results)'
else
    echo 'SKIP app_ssid: requires macOS Foundation and Security frameworks'
fi

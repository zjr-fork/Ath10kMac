# Ath10kMac 定向修复说明

基于用户提供的 Ath10kMac.zip（原项目版本 1.0.0）。仅落实已确认的问题 02、03、12、14、15、16。未修改 firmware、MacKernelSDK、监管数据库、Info.plist、版本号、控制 ABI 或其他未授权问题。未生成 Kext/App 二进制文件。

## 1. 修复清单

| 编号 | 位置 | 修复内容 | 回归验证 |
|---|---|---|---|
| 02 | `src/kext/Ath10kRX.hpp`，`appendRXBatch()` | 在读取 RX 描述符后第一个 payload 字节前要求至少 301 字节；300 字节纯描述符按 Length 丢弃，不读取 `d[300]`。保持后续 decap 的长度验证和合法数据路径。 | `test_rx_pipeline.cpp` 的 `descriptorBoundary()`：299/300/301/313/314/317/318 字节、已映射及未映射 Peer、完整有效帧。 |
| 03 | `src/kext/Ath10kPCIDevice.cpp`，`serviceWMIScan()` STOP_SCAN | 验证 CE3 源 Ring 和 WMI TX 缓冲区已分配、地址有效且长度足够；复用 `validateBMIPipeStructure()` 校验硬件结构；读写索引均必须小于 Ring entries；Ring 忙时保持等待；同步 Ring 后再写描述符。异常返回 `scan-stop-ce3-state` 或 `scan-stop-ce3-sync`，走原 Runtime 错误处理路径，不提交 DMA 或占用 credit。 | `test_wmi_scan.cpp`：10 种异常路径，确认 Ring、TX、sequence、credit 和提交状态不变；另测试合法 busy、slot 31 环绕 0 及原有取消扫描流程。硬件结构验证在 host mock 中模拟。 |
| 12 | `app/Main.mm`、`app/Ath10kAppWire.hpp` | 查询 Info capability bit 256，在扫描结果排序、手动选择、自动重连、实际连接前使用驱动 DFS 能力；查询失败或旧版驱动不报告支持时保守禁止 DFS。实际信道、国家地区、EEPROM、AP 和固件限制仍由原驱动决定。 | `test_app_wire.cpp`：Info 长度、ABI 版本、能力位和 DFS/非 DFS 信道。macOS 真机 DFS 关联未验证。 |
| 14 | `app/Main.mm`、`app/Ath10kSSID.h` | 内部连接、切换、已保存网络身份、选择和去重均使用原始 NSData；不可无损解码的 SSID 显示为 `SSID 0x...`。保存配置兼容既有 UTF-8 NSString 及新的 NSData。UTF-8 凭据保留旧 Keychain service/account；二进制 SSID 使用独立 `.BinarySSID` service 和十六进制 account，避免与同名文本账户冲突。WPA2 PBKDF2 仍使用原始 SSID。未改变按 SSID 归并安全类型的原策略。 | `test_app_ssid.mm`（macOS）：二进制/UTF-8、32 字节边界、旧配置兼容、保存与恢复、Keychain 查询区分；`test_app_wire.cpp`：二进制 SSID 接收。 |
| 15 | `app/Main.mm`、`app/Ath10kAppWire.hpp` | 通用 Response 校验 payload 不超过 512；BSS 统一校验 44 字节固定头、SSID <=32、RSN <=257 且不超出长度、标志位范围及可选扩展长度。支持无扩展、SNR、SNR+Flags 三种已定义 ABI 1 布局。按 RSN 结束位置解析 SNR 与 flags，不再从末尾盲读。拒绝畸形/隐藏/零长 SSID 记录；连接时重复校验，使用已验证 RSN 长度。Info 读取前校验字段长度。 | `test_app_wire.cpp`：短包、超长、RSN 溢出、32/33 字节、0/4/8 字节扩展、隐藏 flags 与 SNR 混淆、Info 版本及能力等。 |
| 16 | `app/Main.mm`、`app/Ath10kSSID.h`、中英文 Localizable.strings | Keychain 删除返回 OSStatus。`errSecSuccess` 和 `errSecItemNotFound` 才移除配置；其他错误保留配置并显示错误。关闭自动重连时仍关闭该功能，但批量删除失败项保留、成功项清除，提示如何重试。 | `test_app_ssid.mm`：成功、已不存在、认证失败、交互受限，以及混合成功/失败的批量删除；中英文本同步测试。 |

## 2. 测试结果

Linux x86_64，Clang 17，C++17，`-O1 -Wall -Wextra -Werror -Wno-unused-function -fsanitize=address,undefined`；运行时 `ASAN_OPTIONS=detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1`。

以下 11 个 C++ 测试目标均编译并运行成功（含真实生产方法提取、host mocks，不是真机硬件执行）：

- `test_app_wire.cpp`、`test_rx_pipeline.cpp`、`test_wmi_scan.cpp`、`test_wmi_bss.cpp`
- `test_network_rx.cpp`、`test_rx_security_diagnostics.cpp`、`test_control.cpp`
- `test_connection.cpp`、`test_regulatory.cpp`、`test_security.cpp`、`test_wmi_runtime.cpp`

Python unittest：49 项中 48 项通过，1 项因原压缩包缺少 `.github/workflows/ath10kmac-release.yml` 报 FileNotFoundError（`test_bootfix.BootFixTests.test_release_requires_host_regressions`）。本轮保留此缺失，未造假或跳过测试以宣称全量通过。中英文 UI 文本独立测试 4/4 通过（包含在 49 项中）。

macOS 原生 `test_app_ssid.mm` 已提供但未执行；当前没有 Cocoa、Foundation、Security 原生 SDK，不能声称 App 编译、Keychain 实际删除、Kext 加载或 PCIe/DFS 实际连接已通过。完整 C++ 测试套件未执行；ASan 检测关闭 leak 检查，与项目 host tests 的惯例一致。

## 3. 本地复验

在项目根目录：

```sh
CXX=clang++ sh tests/run-review-fixes.sh
```

专项脚本不依赖 CI 文件或固件生成流程；Linux 跳过 macOS 原生测试，macOS 自动运行 Foundation/Security 相关测试（删除结果使用模拟返回值，不操作用户实际 Keychain）。原 `tests/run-tests.sh` 也已接入新测试；因原包缺失 CI 文件，运行完整脚本前需从原始仓库恢复真实 workflow。

macOS 构建与真机验收建议：

```sh
make app
make kext
```

请按原项目 README 的构建环境及安装流程操作。建议先在测试机器上验证以下行为：正常非 DFS 扫描/连接、DFS 能力启用和关闭时的关联、正常/取消扫描、UTF-8 与非 UTF-8 SSID 保存和重连、旧 Keychain 凭据读取、删除失败后的重试，以及休眠/唤醒后重新连接。未要求变更的原审查问题（包括 01/13 安全类型降级/归并）仍未修复，不能视为整个项目已完成安全加固。

## 4. 文件范围

修改已有文件 8 个：

- `src/kext/Ath10kRX.hpp`
- `src/kext/Ath10kPCIDevice.cpp`
- `app/Main.mm`
- `app/en.lproj/Localizable.strings`
- `app/zh-Hans.lproj/Localizable.strings`
- `tests/test_rx_pipeline.cpp`
- `tests/test_wmi_scan.cpp`
- `tests/run-tests.sh`

新增文件 6 个：`app/Ath10kAppWire.hpp`、`app/Ath10kSSID.h`、`tests/test_app_wire.cpp`、`tests/test_app_ssid.mm`、`tests/run-review-fixes.sh`、`REVIEW_FIXES.md`（本文档）。

完整项目 ZIP 保留原压缩包中所有路径及未修改文件的原始内容，包含原 firmware 和 MacKernelSDK。统一补丁可用于人工审核，建议从原始项目根目录执行 `git apply --check Ath10kMac_review_fixes.patch`，再按需应用。

## 5. 编译兼容性补丁（本次）

修正 STOP_SCAN 路径的 CE Ring 容量检查：`_ceSrcRings[3].length()` 改为真实 `Ath10kCERing::bytes()`，保留 `_wmiTxBuffer.length()` 和所有边界检查。将 Host Test 的 CE Ring 模拟类型与普通 DMA Buffer 区分，禁止在 Ring 上调用 `length()`。专项 ASan/UBSan 测试 app_wire、rx_pipeline、wmi_scan 全部通过；本地化测试 4/4 通过。Linux 环境无法验证 macOS Kext 实际编译。未修改 firmware 或其他业务逻辑。


## 7. 第五批 App 扫描失败结果处理

`Ath10kAppWire.hpp` 新增 `scanFailed()`，仅当 Info ABI 1 的 scan flags 同时包含 completed 与 failed 时认定为已完成失败扫描。`Main.mm` 在读取 BSS 列表前读取 Info；失败时清空可能的部分结果、显示“Scan again”，不把部分 BSS 列表交给自动重连。唤醒恢复路径也会识别失败扫描并重试/停止自动连接。未改变 Control ABI 版本或 Info 响应长度。`test_app_wire.cpp` 覆盖版本、长度和状态位组合。

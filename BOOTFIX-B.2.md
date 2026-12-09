# BootFix-B.2 — 测试基线与 Runtime 状态修复（候选版）

基线：用户提供的 `Ath10kMac_BootFix-B.1.zip`。本阶段仅修复可独立验证的启动回退、Runtime 状态与测试门槛。保留 1.0.0、Control ABI 1、App 源码、固件、SDK、PCIe/CE 初始化顺序、WPA2、监管策略和原 EFI。原始 B.1 压缩包未修改。

## 修改内容

- 在 PCI Memory/Bus Master 启用及服务发布前申请 Deferred Probe thread call；失败时关闭 PCI provider 并返回 false，BAR0 映射失败时释放已申请的 thread call。删除同步 probe 回退。
- `WMIRuntimeState.prepared` 表示 WMI Runtime 资源准备完成；`active` 仅在 gated timer、runtime power 和 IRQ 启动成功后设置。网络接口允许在 prepared 阶段记录 host enable 意图，但 link-up 和网络 I/O 仍需 active。清理函数同时覆盖 prepared 与 active，避免因状态分离而遗漏停机。
- 检查网络准备、root notification、PM 注册、初始 ON 请求和 arming 结果。前置条件失败时不继续 arming；power block 期间不另起无 gate 的硬件停机。Ready 由 gated arming 成功路径发布。新增 `Ath10kWMIRuntimePrepared`、`Ath10kRuntimeArmingResult`，原 `Ath10kRuntimeActive` 仍表示底层 CE runtime，而 `Ath10kWMIRuntimeActive` 表示 WMI worker。Prepared 未 active 时，Status 返回 NotReady，Info 保留，Restart 拒绝；旧 App 无需改变 ABI。
- TIM/DTIM 测试分别覆盖隐藏 SSID 过滤、可见 SSID 的合法 TIM、非法 DTIM 不覆盖有效缓存。未修改 Beacon 解析器。增加实际提取方法的 prepared/arming/stop、timer/power/IRQ 失败、UserClient Status/Restart 测试。
- 完整测试继续执行后发现另一处基线不一致：connected scan wire 已为 150 ms，旧测试仍要求 100 ms，日志还报告 50/100 ms。同步测试和诊断为 150 ms，保持实际扫描命令不变。
- GitHub Actions 新增独立 Linux host regression job；完整主测试和维护测试均为 macOS build/release 的前置条件，UBSan 配置为遇错停止。维护测试即使主测试失败也会尝试运行，失败不会被忽略。UserClient access 测试遵循 CXX 环境变量。

## 未解决问题（不可把本版当作 DMA/PM 安全修复）

- `changePowerStateTo(1)` 成功只说明请求被接受；本版未增加实际 PM ON 完成等待或改变 PM 注册顺序、ACK 协议。初始化与休眠之间仍缺少完整生命周期互斥，原 DMA 隔离判定与跨实例 quarantine 尚未改造。
- Deferred Probe 的全部失败回收、状态事件代际、IRQ/资源生命周期及真实并发尚未统一；本版的状态分离不能代替这些机制。现有低层 CE 诊断和 WMI worker 诊断含义不同。
- 已保存 WPA2 网络的同名开放 AP 降级、DFS/监管策略一致性等安全问题仍存在，安排在独立 SecurityFix-1。测试期间避免不可信同名开放网络，必要时关闭自动连接。
- ZIP 原本含有未接入测试 runner 的 `test_native_join_observer.cpp`，引用缺失的 `src/kext/Ath10kWCLJoinLifecycle.hpp`、`src/shared/Ath10kNativeBridge.h`。它不属于现有 Kext 构建目标；未伪造依赖或宣称通过该测试。

## 构建、测试与回滚

在 macOS/Xcode 环境解压后执行：

```sh
make clean
make -j2 kext
```

输出 `build/out/Ath10kMac.kext`。使用原 B.1/B App；如果需要重新构建 App，执行 `make app`。仅替换可恢复的备用 USB EFI 中的 Kext，不覆盖唯一可启动 EFI，不改变其他 Kext 或 config.plist。保留 B.1 回滚。出现 panic、启动卡死、DMA quarantine 或反复恢复失败时停止测试并回滚。

在 Linux（Clang、Python 3、OpenSSL 开发包）或适当的 macOS host 环境执行：

```sh
CXX=clang++ UBSAN_OPTIONS=halt_on_error=1 sh tests/run-tests.sh
CXX=clang++ UBSAN_OPTIONS=halt_on_error=1 sh tests/run-maintenance-tests.sh
```

主测试默认 O2，维护测试 O1；Linux 交叉编译不等于原生 Kext 链接。实际本轮验证见 `BOOTFIX-B.2-test-results.txt`。

真机冷启动、热重启、扫描、WPA2 连接、双向流量、空闲和流量下睡眠唤醒。先少量测试，确认无异常再扩大循环次数。记录以下属性：

```sh
ioreg -r -c Ath10kPCIDevice -l -w0 | grep -E 'Ath10k(BuildTag|WMIRuntimePrepared|WMIRuntimeActive|WMIRuntimeStatus|RuntimeArmingResult|Power.*|DMAQuarantine|ConnectionState)'
ioreg -lw0 -p IOService | grep -E 'Ath10kRecovery(Phase|Detail|Power.*|SleepCount|WakeCount|Device.*Events)'
pmset -g log | grep -E 'Entering Sleep state|Wake from|DarkWake from|Kernel Client Acks' | tail -n 20
```

正常启动期可见 prepared=true/active=false，随后 arming 成功结果 0、active=true。Active 不是关联成功或 DMA 安全的证明。睡眠/唤醒仍按 B.1 的验证方法检查实际回调和网关可达性。

## 后续路线

1. B.2：完整 host CI + macOS native build + B.1 已知硬件的回归验证。
2. SecurityFix-1：保存网络安全类型、禁止安全降级、跨实例 quarantine、DMA 隔离语义、DFS 默认策略。
3. BootFix-C：实际 PM readiness、初始化取消点、power epoch、Bus Master 时序、PM ACK。
4. BootFix-D：统一资源所有权和失败回收、诊断事件历史、版本/构建元数据。

后续各阶段独立变更并保留可回滚基线，不在未验证的 B.2 上一次性叠加硬件时序修改。

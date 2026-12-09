# Ath10kMac 1.0.0 — BootFix-A 启动诊断修复版

基线：上一轮 Ath10kMac_security_hardened.zip。保留原始 ABI、版本号、固件、SDK 和安全加固代码。本版未修改 EFI。

## 修改内容
- `runDeferredProbe()` 在 DMA mapper 和 CE 分配前检查已有的原子电源阻塞状态。阻塞时记录 PCI provider 的 `Ath10kRecoveryPhase=probe-power-blocked`，退出，不清除电源阻塞或重试。
- `probeTarget()` 在清理探测状态及硬件访问前检查电源阻塞。
- 仅在 target probe 成功、未被电源阻塞、未隔离 DMA、未运行 runtime 时允许原有的 host-only DMA 诊断；失败时不再执行。
- 添加 `Ath10kBuildTag=BootFix-A` 和 `IOLog` 启动阶段标记（super::start、BAR0、registerService、DMA mapper、CE rings、target probe 返回），不改变 1.0.0 版本号。
- 新增源码顺序测试、实际 probeTarget 方法的电源阻塞回归断言。

本轮不修改 PM ACK、PCI Bus Master 启用顺序、同步回退或运行态 IRQ/DMA 隔离机制，避免混入 BootFix-B。入口检查不是跨整个固件初始化的并发锁；电源通知注册时序也未变。真实启动卡死原因尚未确定。

## 在 macOS / Xcode 构建
在解压后的工程根目录执行：

```sh
xcodebuild -version
make clean
make -j2 kext
```

成功时输出 `build/out/Ath10kMac.kext`。原 Makefile 使用 Apple 链接器生成 Kext，并在末尾检查符号。也可使用工程原有 `.github/workflows/ath10kmac-release.yml` 在 GitHub 分支或手动工作流构建（无需发布 tag）。

当前 Linux 环境已通过 6 个 Mach-O 目标文件交叉编译，但 ld64.lld 不支持所需的 macOS Kext 链接方式，故不提供伪造或不可验证的 `.kext`。不能把目标文件直接复制到 EFI。

## 真机测试
在已知可启动 EFI 的独立 U 盘副本中，仅替换完整 `EFI/OC/Kexts/Ath10kMac.kext`。保留备份、原 `config.plist`、原加载顺序、其他 Kext 和 boot-args。不要用本版覆盖唯一可启动 EFI。若仍卡住，拍摄含 `Ath10kMac: BootFix-A` 及其最后一条可见日志的屏幕。若没有这些日志，也不表示驱动没有运行；需要进一步诊断日志输出或加载阶段。

成功启动后可通过 `ioreg -l | grep -E 'Ath10kBuildTag|Ath10kRecoveryPhase'` 核对 build tag，再测试扫描、连接与睡眠唤醒。若只进桌面而 Wi-Fi 不工作，也不能视为完整修复。

## 本轮验证
- Python unittest：29/29；额外 UserClient access 测试通过。
- ASan/UBSan 主机模拟：reset_sequence（含新增阻塞断言）、power、runtime_irq、dma_policy、irq_fallback、wmi_runtime、control，7 组通过。
- macOS 11 x86_64 目标交叉编译：5 个 C++ 文件及 kmod_info.c 均成功，含项目栈帧限制。
- 未运行完整 C++ 套件；上轮已知 station_maintenance 的 TIM/DTIM 断言问题未修改或重新验证。未完成 macOS Kext 链接或真机验证。

# Ath10kMac 1.0.0 安全加固交付说明

## 修改范围与策略

基于用户提供的原始 ZIP，保守修改安全控制、DMA、IRQ 和电源管理。原始源码压缩包未改动；版本号、App ABI 1、固件、MacKernelSDK 与现有权限策略保留。

## 修改明细

| 文件 | 新增行 | 删除行 |
| --- | ---: | ---: |
| `src/kext/Ath10kPCIDevice.cpp` | 20 | 14 |
| `src/kext/Ath10kPCIDevice.hpp` | 5 | 3 |
| `src/kext/Ath10kPower.cpp` | 41 | 19 |
| `src/kext/Ath10kPower.hpp` | 4 | 1 |
| `src/kext/Ath10kRuntime.cpp` | 11 | 3 |
| `src/kext/Ath10kUserClient.cpp` | 2 | 1 |
| `src/shared/Ath10kControl.hpp` | 17 | 0 |
| `tests/extract-production.py` | 1 | 1 |
| `tests/test_board_flow.cpp` | 4 | 4 |
| `tests/test_control.cpp` | 16 | 7 |
| `tests/test_dma_radio.cpp` | 11 | 1 |
| `tests/test_irq_fallback.cpp` | 1 | 1 |
| `tests/test_power.cpp` | 22 | 5 |
| `tests/test_runtime_irq.cpp` | 5 | 0 |

共 14 个修改文件，新增 160 行，删除 60 行（含测试与注释）。

### FIX-01 电源管理

- requestPowerEvent 传播 WorkLoop 执行结果；系统休眠/设备关闭在共享硬件 gate 内停机、验证 PCI Bus Master 禁用。
- 新增 PowerState::dmaIsolated 和 Ath10kPowerDMAIsolated（最近一次休眠停机的隔离验证结果），重复电源事件不重复访问已经断电的 PCI。
- _powerIOBlock=3 为失败锁定；后续唤醒保持 I/O 阻塞，且不允许不安全重载；两种上电通知均到达后清理仍活跃的旧运行时。
- 正常休眠保留原有成功确认；不安全的停机或派发失败请求 1,000,000 微秒的有限 PM 超时，不伪装成成功。超时不是取消强制休眠的机制，也没有新增异步恢复线程。失败仍需诊断/重启。

### FIX-02 DMA 生命周期

- stopDMAForRelease 加入 CE 配置、runtime 和中断状态；forceIsolation 在休眠路径即使没有当前命令所有权也验证 PCI Bus Master 已关闭。
- CE 初始化开始前设置可能已编程标志，仅在验证反配置成功后清除；失败时隔离并保留无法安全释放的映射。
- 保留原有 PCI 总线主控回读、1ms 等待与 quarantine 机制；不改变 DMA 分配、缓存或描述符 ABI。PCI 配置回读不能独立证明所有平台的在途事务均已排空。

### FIX-03 IRQ

- IRQ failure 标志在现有 IRQ 自旋锁下读取，mask/unmask 不再忽略已锁定异常。
- 修正 MSI/INTx 恢复回读为比较实际期望值，而非隔离前值；拒绝无效 PCI 回读及 stopRuntimeCEIRQ 的全 1 core control 值。

### FIX-04 UserClient

- validRequestShape 按操作统一约束 version/index/length，保留原来的业务状态和身份检查。
- ABI 仍为 Request 528 字节、Response 644 字节；原 App 生成的零初始化请求兼容。第三方调用者若使用非零的无效 index/length 将被拒绝；不检查未声明的 payload 尾部，以兼容旧缓冲区。
- 电源阻塞时拒绝变更运行状态的命令；只读状态查询和原有受保护的 Restart 路径保留。

## 验证结果

- Python unittest discover：26/26 通过。
- 六个重点 C++ 测试（clang++，-O1，ASan/UBSan）：power、control、runtime_irq、irq_fallback、dma_radio、wmi_runtime 全部退出码 0。
- 项目完整 tests/run-tests.sh（CXX=clang++）已运行，退出码 134；运行至 test_station_maintenance.cpp:123 的 TIM/DTIM 断言时中止，后续测试未全部执行。
- 从未修改的 ZIP 重新提取原始源码、使用相同 -O2 ASan/UBSan 参数独立运行 test_station_maintenance.cpp：同一行同一断言失败，退出码 134。此已存在问题不在本次变更范围内。
- 使用附带 MacKernelSDK 和 Makefile 默认功能宏，clang++ -target x86_64-apple-macos11 -O2 -mkernel -fapple-kext 编译 Ath10kPCIDevice、Ath10kPower、Ath10kRuntime、Ath10kUserClient、Ath10kNetwork 五个翻译单元为 Mach-O x86_64 .o，全部通过；包含 -Wframe-larger-than=4096 -Werror=frame-larger-than 检查。
- git apply --check 及实际应用补丁验证通过，修改文件字节一致。

## 尚未验证与风险

- 当前为 Linux 主机，未运行 macOS Xcode/xcrun、完整 Kext 链接/符号验证、签名、加载和物理设备测试；交叉编译不能替代这些步骤。
- 无法保证强制休眠失败情况下 OS 不会继续断电，也不能用 PCI 配置回读证明所有在途 DMA 在全部硬件上结束。
- Deferred probe 初始化阶段的休眠竞争、原有 WorkLoop/终止生命周期和 PM 通知跨 CPU 真实排序，仍需硬件验证；本次不进行架构重写。
- 建议先在备用可恢复系统测试，不要直接替换唯一可启动的驱动。

## 建议真机验收

1. 在解压后的项目根目录运行 `make clean && make -j4 kext`；再运行 `make app`。若使用既有 Git 工作区，则先备份并使用独立补丁。
2. 在有线网络或备用恢复方式下，测试 QCA6174/QCA9377 各自的冷启动、扫描、WPA2 连接、重连、断开、数据传输与卸载。
3. 验证连接空闲和持续收发流量时的休眠/唤醒（分别覆盖 MSI 与 INTx，另测试轮询构建 RUNTIME_IRQ=0）。
4. 查看 IORegistry 的 Ath10kPowerStatus、Ath10kPowerDMAIsolated、Ath10kPowerIOBlocked、Ath10kDMAQuarantine，并检查系统日志。正常休眠预期 suspended-quiesced，正常唤醒 wake-restart-required；隔离失败为 suspended-dma-isolation-failed 或 wake-power-transition-failed，不应恢复旧 DMA/IRQ。
5. 遇到隔离失败不要强制重载或继续使用旧实例；保留日志，重启恢复。

## 交付方式

- 完整 ZIP 为干净的源码快照，包含原有固件、SDK 和项目配置；为避免覆盖原 Git 历史，剔除 Git 元数据及 macOS ZIP 杂项。保留原文件 Unix 权限。
- 独立 patch 不含 Git 元数据、固件和报告，可以在原项目根目录执行 `git apply --check Ath10kMac_security_hardening.patch`（使用补丁的实际路径），确认后 `git apply Ath10kMac_security_hardening.patch`。

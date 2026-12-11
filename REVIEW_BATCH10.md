# V6：独立修复审查项 10（Restart 失败）

基线为 `Ath10kMac_review_fixed_v5.zip`。不修改 firmware、MacKernelSDK、监管数据、App、Control ABI、版本、BuildTag、构建默认值或其它审查任务。

## 缺陷

`requestDeviceRestart()` 在硬件 gate 内终止活动 runtime，再设置 `_reprobeRequested`。`controlRequest()` 在 gate 外调用异步 `terminate(kIOServiceRequired)`，失败时直接在 gate 外清除 `_reprobeRequested`，且未区分 runtime 已停止和终止被拒绝，未发布失败诊断。重试与 PM/stop 的交叉路径缺乏明确处理。

## 修复

- Restart 准备仍在硬件 gate 内；拒绝已 inactive、PM teardown、系统睡眠、已有请求、无 PCI、已有 DMA quarantine、不可重启的电源状态及仅 prepared 的 deferred worker。活动 runtime 走原 `endWMIRuntime()`。停机后再次检查 quarantine 与电源 block（优先睡眠通知可能在等待 gate 前设置 block）。
- `controlRequest()` 保持设备引用，使用 `getWorkLoop()` 指向的 `_networkWorkLoop`（与 WMI 相同的 gate，owner 引用直到 `free()` 才释放），避免终止后依赖 `stop()` 可释放的 `_wmiWorkLoop` 引用。控制请求在 gate 内重新检查 inactive、PM teardown 和 WMI WorkLoop 是否就绪；closeControl 原路径不变。
- `terminate(kIOServiceRequired)` 仍在 gate 外执行，成功分支及原 `stop()` 中的安全 DMA 释放和 PCI rematch 流程保持不变。不添加同步 terminate、强制 PCI rematch、原地 runtime 重启或 DMA 释放捷径。
- 终止返回 false 后，通过同一 gate 执行 `controlRestartFailed()`。若服务已 inactive、PM teardown 已接管、PCI 不再存在或请求不再有效，不接触 provider，不覆盖 teardown/rematch 所有权。否则清除 pending 请求，记录失败；仍返回 `kIOReturnNotReady`。后续受保护的 Restart 可再次请求 terminate，不重复停止已经停止的 runtime。
- 新诊断（首次相关尝试/失败时发布，非启动必有）：`Ath10kRestartTerminationFailed`（开始新尝试时 No，失败回调完成时 Yes）、`Ath10kRestartTerminationFailures`（本实例累计被拒绝且完成 gated 失败处理的次数）。在非挂起、无 quarantine、允许重启的电源状态下更新 `Ath10kWMIRuntimeStatus`、`Ath10kConnectionError`、PCI `Ath10kRecoveryPhase` 为 `restart-terminate-failed`，附 `Ath10kRecoveryDetail`。睡眠或 quarantine 交叉时保留原 PM/安全诊断。
- 不修改 `_power.needsRestart`、`dmaIsolated`、`_powerIOBlock`、DMA quarantine 或 DMA ownership。PM teardown 将 `needsRestart` 理解为休眠交接；不能拿它伪装普通 Restart 失败。Info 位定义保持不变。正常 awake 失败后 Status 报 inactive runtime，App 原有恢复逻辑按 inactive 进行有限次重试；wake 失败仍使用原 wake restart bit。用户态没有新增操作或 UI。

## 范围和限制

- 本次仅修复 Restart failure 路径，不宣称消除 R01 所有 UserClient/WorkLoop 生命周期风险，也不宣称消除从 gated preparation 到异步 terminate 之间所有 PM/IOService 交叉。原 stop/PM teardown、隔离与 rematch 检查仍是最后安全边界。
- Host 模拟真实提取的方法并注入 terminate false/重复调用/PM/stop 状态变化；不模拟完整 XNU termination 状态机、真实 PCI/DMA 或实际系统休眠。
- macOS V6 原生构建、加载 UUID、正常 restart/rematch、实际 sleep/wake、后续网络连通性仍需本地验收。不要为测试而在真机故意破坏 DMA 或触发不安全的终止失败；失败注入在 Host 测试执行。

## 验收

`MallocNanoZone=0 CXX=clang++ sh tests/run-review-fixes.sh`（macOS 可省略 malloc 变量），然后 `make clean; make kext; make app`。正常部署后检查实际加载 UUID 和匹配构建；在可承受短时断网且有本地恢复能力的环境，用 App 正常恢复流程验证 restart/rematch；不要远程强制卸载正在使用的驱动。诊断见 `Ath10kRestartTerminationFailed|Ath10kRestartTerminationFailures|Ath10kRecoveryPhase|Ath10kRecoveryDetail|Ath10kWMIRuntimeActive|Ath10kWMIRuntimeStatus|Ath10kDMAQuarantine|Ath10kPMTeardownSafe`。

下一批：17、19、22、23；11 暂缓、18 待原仓库确认。

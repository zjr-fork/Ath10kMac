# V8.3 App：独立 Ath10k Wi-Fi 开关

## 目标与范围
- V8.2 已由用户确认完成原生构建并运行。本次在此基础上推进台账编号 24。
- 新增“启用 Ath10k Wi-Fi”复选框，调用现有 ABI 1 `AthControl::WiFiEnabled`，不修改 Kext、Firmware、SDK 或 Control ABI。
- 通过匹配的 `Ath10kPCIDevice` Registry ID 读取 `Ath10kWiFiEnabled`，避免把系统网络接口 `Ath10kInterfaceEnabled` 或合成状态 `Ath10kNetworkEnabled` 混为一谈。

## 行为
- 关闭：Kext 现有 `setNetworkEnabled(false, true)` 会清除链路授权、请求连接 teardown、取消活动扫描并下链；App 等待 Status 反映结果。
- 打开：调用 `WiFiEnabled` 恢复用户意图。仅当 macOS 网络接口也启用、Status 有效 `NetworkEnabled` 后，App 才恢复初始扫描/网络列表流程。
- 开关仅控制 Ath10k 驱动的 Wi-Fi 用户意图，不改变 macOS 网络服务/接口的启用状态。
- 读取不到对应设备属性时，开关保持禁用，避免以猜测状态发送控制请求。
- 此项不写入 App `NSUserDefaults`；它显示当前 Kext 实例状态。Kext 实例重建时，现有 `_wifiEnabled=true` 默认值仍生效。

## 实现验证
- 新增双语 UI 本地化、设备 Registry ID 匹配、ABI request index、运行态门控以及重新启用后的扫描衔接静态契约。
- BuildTag 更新为 `V8.3-app`；仅 App 发生修改。
- 当前环境无法执行 macOS Cocoa/IOKit 原生编译与状态栏交互验收。V8.3 必须在用户 macOS/Xcode 环境构建运行后，才能将本项从“源码完成”转为“原生验收完成”。

## 真机验收要求
1. 打开设置，确认“启用 Ath10k Wi-Fi”初始状态与 IORegistry `Ath10kWiFiEnabled` 一致。
2. 关闭开关，确认当前连接安全断开、扫描终止，`Ath10kWiFiEnabled=No`；`Ath10kInterfaceEnabled` 不应因 App 开关而被改写。
3. 再打开开关，确认 `Ath10kWiFiEnabled=Yes`；若 macOS 网络接口关闭，App 不应启动扫描/连接，并应提示启用 macOS 网络接口。
4. 在 macOS 网络接口启用时打开开关，确认扫描可恢复并可重新连接。
5. 单独通过 macOS 网络设置停用/启用接口，确认 Ath10k 用户开关状态不被覆盖。

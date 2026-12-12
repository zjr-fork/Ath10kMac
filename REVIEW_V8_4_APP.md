# V8.4 App：macOS 原生风格 Wi-Fi 状态菜单

## 目标

按用户要求，Ath10k Wi-Fi 启用/关闭的显示与操作参考 macOS 原生 Wi-Fi 状态菜单，而不是把开关放在 Ath10k 设置窗口的普通复选框中。该入口仍属于 Ath10k Connectivity 自己的状态栏菜单，不会注册成 macOS Control Center 中的系统原生 Wi-Fi 控件；当前驱动向 macOS 提供的是以太网风格网络接口。

## 实现

- 状态栏下拉菜单顶部显示 `Wi-Fi: On` 或 `Wi-Fi: Off`。
- 状态行下方提供 `Turn Wi-Fi Off` 或 `Turn Wi-Fi On` 操作。
- Wi-Fi 关闭时，状态栏图标使用 `wifi.slash`；Wi-Fi 打开但未关联时仍显示普通 Wi-Fi 图标；连接时继续按信号强度显示。
- 关闭时清除缓存扫描结果并隐藏保存网络/附近网络列表，避免用户选择陈旧扫描项。Ath10k 已打开但 macOS 网络接口未启用时，同样隐藏缓存网络，并明确提示先启用系统网络接口。
- 移除设置窗口内的 `Enable Ath10k Wi-Fi` 复选框，控制入口统一放在状态菜单。
- 菜单状态由同一 `Ath10kPCIDevice` Registry ID 对应的 `Ath10kWiFiEnabled` 属性初始化，点击时调用既有 `AthControl::WiFiEnabled` ABI。
- 不使用 CoreWLAN `setPower:`，不关闭 macOS 其他 Wi-Fi 服务，也不修改 macOS 网络接口启用状态。
- 启用后仍要求 macOS 网络接口有效，App 才能扫描或连接。

## 版本与范围

- App BuildTag：`V8.4-app`
- Kext：不变（V7 BootFix-B.3b）
- Firmware / SDK / Control ABI：不变
- 本次只改 App UI 与菜单状态呈现。

## 自动化验证

本轮结果：本地化 + App 契约专项 `13/13` 通过；Python 全量 `64/65` 通过，唯一错误来自上传源码包未包含 `.github/workflows/ath10kmac-release.yml`，不是 V8.4 App 测试失败。macOS AppKit 原生构建尚需在目标 Mac 上执行。

- 双语本地化键一致性。
- App 静态契约：菜单状态项、开关操作、图标关闭态、旧设置复选框移除、未调用 CoreWLAN 电源 API、网络接口不可用时隐藏旧扫描列表、关闭后及时清理菜单状态。
- 扫描取消、下载速率和连接日志隐私既有契约继续回归。

## macOS 原生验收

1. 构建并启动 V8.4，菜单顶部显示正确的 `Wi-Fi: On`。
2. 菜单显示 `Turn Wi-Fi Off`；点击后驱动属性变为 `Ath10kWiFiEnabled=No`。
3. 状态栏图标变为关闭样式，附近网络及已保存网络列表不再显示；Wi-Fi 打开但 macOS 网络接口关闭时，也不显示旧扫描列表。
4. 菜单显示 `Wi-Fi: Off` 与 `Turn Wi-Fi On`；点击后恢复 `Ath10kWiFiEnabled=Yes`。
5. macOS 网络接口停用时，Ath10k 开关仍可反映自身状态，但不能扫描/连接；接口重新启用后恢复扫描能力。
6. 确认 macOS 原生 Wi-Fi 服务和其他网络接口不受 Ath10k 开关影响。

## 参考

Apple Support, “Use the Wi-Fi status menu on Mac”:
https://support.apple.com/en-asia/guide/mac-help/mchlfad426fa/27/mac/27

Apple Support, “Wi-Fi menu icons on Mac”:
https://support.apple.com/en-ie/guide/mac-help/mchlcedc581e/27/mac/27

## V8.4 编译反馈修正（2026-12-12）

用户在 macOS 原生构建时报告 `app/Main.mm:704` 的 `connecting` 局部变量触发 `-Werror,-Wunused-variable`。该变量在 `updateStatusIcon` 中未被读取；图标动画实际由 `animating` / `animateIcon` 控制，因此删除未使用声明，不改变运行时行为，也不降低编译警告级别。

修正后专项回归：
- App 本地化：4/4 通过。
- V8 App 契约：10/10 通过（新增检查防止该未使用变量回归）。
- 版本同步：3/3 通过。
- 目标环境 macOS Cocoa 原生编译：仍需在 macOS 上复验；当前修复环境为 Linux，未将静态测试冒充原生编译成功。

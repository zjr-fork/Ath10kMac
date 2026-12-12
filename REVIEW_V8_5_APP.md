# V8.5 App：参考截图的原生 Wi-Fi 滑动开关

## 目标

用户提供了 macOS Wi-Fi 开关截图，要求启用/关闭使用开关组件样式：左侧 `Wi-Fi` 标签，右侧蓝色滑动开关，而不是 V8.4 的 `Wi-Fi: On/Off` 状态文字和 `Turn Wi-Fi On/Off` 操作文字。

## 实现

- 使用 AppKit `NSSwitch`，不手工绘制轨道或圆形 knob，交由 macOS 按系统外观与 Accent Color 渲染。
- 自定义菜单行宽 300 pt；用户反馈内间距偏大后，将原来的 14 pt 水平左右边距及标签/开关间距统一减半为 7 pt，行高由 44 pt 减半为 33 pt，使开关控件上下余量也减半。标签靠左，开关靠右；最初一次对齐尝试曾加入专用分割线视图；该方案已按用户后续澄清撤销，不作为当前实现。
- 状态由对应 QCA9377 PCI 设备 Registry ID 下的 `Ath10kWiFiEnabled` 属性读取；开关点击调用既有 `AthControl::WiFiEnabled`。
- NSSwitch 的 VoiceOver label/value/help 随已知状态更新；驱动不可用、状态未知或唤醒恢复时开关禁用。
- 用户点击 NSSwitch 后，先取消当前 NSMenu tracking，再执行原有控制请求并重建菜单，避免在 AppKit 正处理控件事件时移除承载控件的 NSMenuItem。
- Wi-Fi 关闭时仍清除扫描结果、隐藏缓存网络、隐藏下行速率，并切换 `wifi.slash` 状态图标。

## 边界

- 这是 Ath10k Connectivity 自己的状态栏菜单开关，不会把 QCA9377 注册为 macOS Control Center 的系统 Wi-Fi 控件。
- 只控制 Ath10k Kext 的 `WiFiEnabled` 状态，不修改 macOS 以太网风格网络接口的启用状态，也不调用 CoreWLAN `setPower:`。
- Kext、Firmware、SDK、Control ABI 1 及产品版本 1.0.0 不变；只更新 App UI，BuildTag 为 `V8.5-app`。

## 自动化验证

- App 本地化：4/4 通过。
- 本轮原生开关布局定向回归：21/21 通过（App 契约 13/13、本地化 4/4、版本同步 3/3、启动权限 1/1）；App 契约覆盖 NSSwitch 类型、系统 regular control size、target/action、菜单自定义视图、状态同步、不可用禁用条件、既有 ABI 与 macOS 接口隔离，以及开关行与分割线端点对齐。
- 版本同步：3/3 通过。
- 启动脚本执行权限：`scripts/run-connectivity.sh` 已设为 `0755`，并增加归档前权限回归检查。
- 此前完整 Python 测试：69 项中 68 项通过，唯一错误是上传包未包含 `.github/workflows/ath10kmac-release.yml`；本轮新增布局契约后未重新执行全量套件，也没有伪造该 Workflow。
- macOS AppKit 原生编译与真实菜单交互未在当前非 macOS 环境执行，必须在目标 Mac 验收。

## macOS 原生验收

1. 执行 `make app`，确认 `-Wall -Wextra -Werror` 原生编译通过。
2. 打开状态栏菜单，确认顶部行左侧为 `Wi-Fi`，右侧为系统原生滑动开关；On 时应显示系统 Accent Color，Off 时呈现系统关闭态。
3. 点击开关，确认菜单安全关闭/刷新，驱动 `Ath10kWiFiEnabled` 状态同步变化。
4. 关闭时确认 `wifi.slash`、缓存网络清理和下行速度隐藏继续正常；打开时确认网络接口有效后恢复扫描。
5. 确认 macOS 自身网络接口及其他 Wi-Fi 服务没有被开关改变。


## V8.5 开关行内间距调整

用户反馈原生开关行内部留白过大，要求将当前内间距缩小一倍。本次仅调整该行布局：

- 行高从 44 pt 调整为 33 pt（基于 NSSwitch 约 22 pt 高度，垂直余量从约 11 pt/侧减半为约 5.5 pt/侧）。
- 标签左边距从 14 pt 调整为 7 pt。
- 开关右边距从 14 pt 调整为 7 pt。
- 标签与开关之间的间距从 14 pt 调整为 7 pt。
- NSSwitch 尺寸、控件 Regular 样式、字体、状态同步、可用性、Action/ABI 和菜单分隔线均保持不变。
- `tests/test_v8_app_contract.py` 增加/更新布局契约，确保 33 pt 行高及 7 pt 水平间距，并阻止旧尺寸回归。

该修改属于 V8.5 App 视觉布局微调，BuildTag 仍为 `V8.5-app`；需要目标 Mac 重新执行 `make app` 并实际查看菜单行密度。

## V8.5 开关行与分割线对齐（初次方案，已被后续修正取代）

初次方案误将开关下方新增专用分割线；用户随后澄清，目标是“已保存网络”上方既有分割线，且必须保持该线本身不变。以下记录仅作为历史，不代表当前实现：

- 标签左边缘与分割线左端同为 7 pt。
- NSSwitch 右边缘与分割线右端同为菜单行宽减 7 pt。
- 分割线使用 `NSColor.separatorColor`，并按 backing scale 绘制单物理像素厚度。
- 只替换紧随 Wi-Fi 开关行的分割线；菜单其余分隔项保持原生 `NSMenuItem.separatorItem`。
- 保持 33 pt 行高、Regular NSSwitch、7 pt 标签/开关间距、状态同步和 `WiFiEnabled` ABI 不变。
- 新增静态契约测试，检查标签、开关、分割线使用同一水平基准。

该改动为 V8.5 App 菜单的视觉对齐微调，BuildTag 仍为 `V8.5-app`。macOS AppKit 原生构建与真实菜单像素对齐仍需在目标 Mac 验收。


## V8.5 菜单行最终修正：移除连接状态行并对齐既有分割线

根据用户提供的实际菜单截图及进一步澄清，撤销新增的 `WiFiToggleMenuSeparatorView`，不再自绘、不更改、不移动分割线。当前菜单布局调整为：

- 完全移除 Wi-Fi 开关下面的“已连接到 …”状态展示行（以及已连接/连接中/一般状态摘要行）；连接详情仍保留在设置窗口和状态栏图标状态中。
- 保留原本位于“已保存网络”上方的原生 `NSMenuItem.separatorItem`，不修改它的类型、绘制方式、颜色、厚度或 inset。
- Wi-Fi 开关行左侧 `Wi-Fi` 标签左边缘及右侧 `NSSwitch` 右边缘分别按原生分割线可见端点对齐；行内沿用 7 pt 水平 inset，33 pt 行高和 Regular NSSwitch 不变。
- 菜单顺序在正常状态下为：Wi-Fi 开关行 → 原生分割线 → “已保存网络”标题（若有可显示的已保存网络）→ 网络条目。失败状态下仍按原有行为在分割线后插入 Retry 项。
- 删除 `_menuHeading` 状态行和其更新逻辑；`updateMenuProgress:` 不再尝试更新已移除的菜单标题行。
- 新增/更新静态契约，明确禁止重新引入自定义分割线、连接状态展示行，并确认开关行仍使用原生分割线的对齐基准。

定向测试：App 契约 13/13、本地化 4/4、版本同步 3/3、启动脚本权限 1/1，合计 21/21 通过。该结果为静态/脚本级测试，不代表 AppKit 原生编译或真实菜单像素验收；需要在目标 macOS 执行 `make app` 后检查实际对齐。


## Follow-up visual alignment correction

- The supplied menu screenshot showed the Wi-Fi label and switch extending beyond the existing native separator endpoints.
- Corrected only `kWiFiToggleRowHorizontalInset` from 7 pt to 14 pt to match the visible inset of the retained `NSMenuItem.separatorItem`.
- The original native separator remains unchanged; no custom separator view was introduced. The row height remains 33 pt and the NSSwitch remains Regular size.

## V8.5 状态栏图标及实时下行速度字号调整

根据用户要求调整状态栏组合图像：

- 状态栏 Wi-Fi SF Symbol 配置字号由 14 pt 调整为 16 pt；无速度显示时直接使用 16 pt 图标。网络列表及其他菜单 Wi-Fi 图标保持原尺寸，不受本次修改影响。
- 实时下行速度使用 12 pt 等宽数字字体，移除速度文字前的向下箭头，不再显示 `↓`。
- 速度开启时，组合图像直接按 Wi-Fi 图标的原生 NSImage point size 绘制，不再将图标缩放进旧的 17×16 pt 限制框；组合图像高度调整为 20 pt，文本按自身高度垂直居中。
- 下载速率采样、RX 字节来源、KB/s 最小单位、MB/s/GB/s 单位转换、用户偏好和状态栏菜单交互保持不变。

定向回归：V8 App 契约 14/14、本地化 4/4、版本同步 3/3，合计 21/21 通过。另运行启动脚本权限测试后记录其结果。当前环境非 macOS，AppKit 原生编译和真实 Retina 菜单栏视觉效果仍需在目标 Mac 执行 `make app` 验收。


## V8.5 初次扫描时“附近网络”标题对齐修正

根据用户最新提供的首次扫描菜单截图核对：原 `headingLabel.frame` 左边界设为 14 pt，但 `NSTextField labelWithString:` 的可见字形自身还存在约 3 pt 的左侧字形留白，导致“附近网络”可见文字比既有原生分割线端点向右缩进。

- 将“附近网络”标题控件的 frame x 从 14 pt 调整为 11 pt，使可见字形左边缘与现有 `NSMenuItem.separatorItem` 的可见左端对齐。
- 仅调整标题控件位置；不改变任何原生分割线的数量、位置、类型、绘制、颜色、厚度或 inset。
- Wi-Fi 开关行、扫描提示、spinner、菜单行高及网络列表布局均不改动。
- 新增静态契约，固定检查标题 frame 使用专用 11 pt 偏移，并确认未引入自绘分割线。

本次自动化验证：App 契约 15/15、本地化 4/4；版本同步与归档权限检查另行执行。截图提供了视觉依据，但 AppKit 原生字形外接框仍需在目标 macOS 上复核，不能仅凭静态测试宣称像素级真机验收完成。


## V8.5 后续尺寸与速率单位修订

根据用户最新要求：

- Wi-Fi 开关行的左右水平 inset 从 14 pt 调整为 12 pt；既有“已保存网络”上方 `NSMenuItem.separatorItem` 不变，开关仍为 `NSSwitch` Regular、33 pt 行高。
- 状态栏 Wi-Fi 图标 SF Symbol 配置字号从 16 pt 调回 14 pt，以匹配用户观察到的 macOS 原生 Wi-Fi 图标视觉大小。网络列表、保存网络条目等其他 Wi-Fi 图标不变。
- 实时下行速度保持 12 pt 等宽数字，不显示向下箭头。单位显示从 `KB/s`、`MB/s`、`GB/s` 缩写为 `K/s`、`M/s`、`G/s`。
- 只修改单位标签，不修改 1000、1,000,000、1,000,000,000 bytes/s 的十进制分档、RX 计数来源、采样周期或速率计算。组合图像宽度的预估字符串同步改为 `999.9 G/s`。
- `V8.5-app` BuildTag、Kext、Firmware、Control ABI 和网络控制逻辑保持不变。


### 最新修订的回归结果

- `tests/test_v8_app_contract.py`：15/15 通过，覆盖状态栏图标 14 pt、下行文字 12 pt、无箭头、K/s/M/s/G/s 后缀、十进制单位阈值、Wi-Fi 开关行左右 12 pt inset。
- `tests/test_app_localization.py`：4/4 通过。
- `tests/test_version_sync.py`：3/3 通过。
- `tests/test_app_launcher_permissions.py`：1/1 通过。
- `tests/test_traffic_rate.cpp`：ASan/UBSan 编译及运行通过；该专项验证 RX 速率采样算法，格式后缀由 App 显示层处理。
- 上述测试不等同于 macOS AppKit 原生编译；需在目标 Mac 执行 `make app` 验收。

## V8.5 状态栏 Wi-Fi 点击区域收窄

根据用户提供的状态栏截图，实时下行速度显示开启时，Wi-Fi 状态栏项目的左右可点击空白区域过宽。

- 原实现将 `_statusItem.length` 设为 `display.size.width + 8`，即在组合图像宽度外额外分配 8 pt 状态栏宽度。
- 现改为 `_statusItem.length = display.size.width`，移除这 8 pt 额外宽度；在系统按内容居中布局时，相当于左右两侧各减少约 4 pt 的额外点击区域。
- 图标、速度文字、组合图像内容、图标间距、数字字体、单位、采样逻辑和菜单动作均不变。
- 未使用私有 API，也未替换 NSStatusItem/NSStatusBarButton；只调整公开 `NSStatusItem.length` 分配宽度。Apple 文档将该属性定义为状态栏为 status item 分配的宽度。
- 未开启速度显示时，仍沿用 `NSSquareStatusItemLength`，保持纯图标模式的方形状态栏项目尺寸。

定向回归：App 契约 16/16、本地化 4/4、版本同步 3/3、启动脚本权限 1/1，合计 24/24 通过。Linux 环境不能执行 AppKit 原生编译；实际 hit target 和 Retina 菜单栏视觉仍需目标 Mac 验收。

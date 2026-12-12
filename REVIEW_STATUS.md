# Ath10kMac 代码审查与修复台账

基线：V3（2026-12-10）。本台账记录审查编号、代码修复及验证状态；代码修复不等于全部硬件验收。

## V8.2 修正（App only）

- 按用户要求移除状态栏上传速度，只显示 Wi-Fi 图标旁单行实时下行速度；设置文案同步为“显示 Wi-Fi 实时下行速度”。
- 只采样 `Ath10kDataRxBytes`，不再读取 TX 字节计数；最小单位固定 KB/s，空闲显示 `0.0 KB/s`，不使用 B/s；较大值显示 MB/s/GB/s。
- 沿用原 `Ath10kShowTrafficRate` 偏好键，不改变用户原有开关状态；App BuildTag 更新为 V8.2-app。Kext、Firmware、Control ABI 不变。
- 真机原生构建与状态栏显示待用户确认。见 [V8.2 App 修正记录](REVIEW_V8_2_APP.md)。

## V8.1 修正（App only）

- 用户已确认 V8-app 部署，网速显示异常；V8.1 改为 Wi-Fi 图标右侧双行（上行在上、下行在下），从实际驱动 Status 控制采样，按打开 UserClient 时记录的设备 Registry ID 获取计数；增加 `[traffic]` 诊断。具体真机根因及显示验收仍待确认。
- 不更改 Kext、Firmware 或 Control ABI；其他剩余任务及不再安排性能测试的决定保持不变。见 [V8.1 修正记录](REVIEW_V8_1_APP.md)。

## 当前进度快照（2026-12-12，V8 App / V7 Kext）

- 用户明确取消后续网络性能测试；不再安排 iperf3、CDN 下载速度、VHT 对照、TX Ring/HTT Completion 或 RX Reorder 性能优化。11 未完成且不在当前范围。历史测试结果保留。30 分钟以上睡眠及后续重复睡眠暂缓。
- V7 真机功能验收 15/34（44.1%，沿用历史口径）；正式代码审查修复仍 21/23（91.3%）。三种扫描模式、DFS 部分被动扫描、en2 down/up、手动断开重连及首次短睡眠功能通过；第二轮恢复亦成功。原有未验证边界保留。
- V8/V8.1/V8.2 App 源码：网络列表取消加密类型后缀、实时下行速度单行显示（只采样 RX，最小 KB/s）、扫描取消入口和拒绝部分结果自动连接、App 连接/Restart/Keychain 返回码日志、文档同步。网速开关不是独立 Wi-Fi 电源控制，24 仍待开发。
- V8 Host：10 个 C++ ASan/UBSan 专项目标通过，App 本地化及 V8 静态契约各 4/4；Python 59/60，唯一错误为 18 原 Workflow 缺失。macOS 原生 App 构建及真机验收待完成，28 Keychain 根因待实际返回码。详见 [REVIEW_V8_APP.md](REVIEW_V8_APP.md) 和 REVIEW_V8_TEST_RESULTS.txt。
- V8 保持 Kext、Firmware、SDK、ABI 1、版本及 BootFix-B.3b 不变；源码包不包含旧 build 产物。

## 历史进度快照（2026-12-11，V7）

- **正式代码审查修复：21/23（91.3%）**。已修编号：01、02、03、04、05、06、07、08、09、10、12、13、14、15、16、17、19、20、21、22、23。此数字只统计正式审查问题的代码修复，不代表真机验收完成率。
- **剩余 2 项**：11（P3，按用户确认继续暂缓）、18（P3，等待原始仓库提供/确认 Release Workflow 来源）。
- **V7 Host 专项验证**：`tests/run-review-fixes.sh` 在 Clang `-O0` 下通过 9 个 C++ ASan/UBSan 专项目标；App 本地化 4/4、Makefile 依赖测试 2/2、日志契约测试 2/2、扫描覆盖契约测试 3/3、日志开关四配置矩阵通过。macOS Foundation/Security `app_ssid` 在 Linux 环境跳过。
- **Python 验证**：全量发现 56 项，55 项通过；唯一错误仍是问题 18 对应的原始 `.github/workflows/ath10kmac-release.yml` 缺失。未新增伪造 Workflow，也未跳过该测试。V7 版本同步测试全部通过。
- **维护回归**：`run-maintenance-tests.sh` 已观察到 PM trace、station maintenance、CSA 三项通过；整套命令在 300 秒执行上限处被终止，不能记为完整通过。
- **原生构建证据**：V5 的 `make clean; make kext; make app`、Kext 符号检查和相关 macOS 专项结果仍只属于 V5。V6/V7 macOS 原生构建、加载 UUID/BuildTag 对应关系仍待用户本机验收。
- **真机网络证据**：沿用 V6 阶段性结果：WPA2 connected、Port Authorized、WMI MSI worker active、DMA quarantine No；百度 DNS、百度 HTTPS HTTP 200、中国大陆 CDN 50 MiB 下载成功；223 秒窗口内 TX/RX 增长且所列 RX drop 分类未增加。V7 尚无新的真机构建或硬件测试结果。
- **当前工程策略**：V7 只修改 Makefile 依赖、日志门控/命名、扫描覆盖诊断；未修改 Firmware、MacKernelSDK、Control ABI、版本、BuildTag、CCMP Replay Protection 或 TX/RX 数据路径。继续先确认 en1/en2 与 Ath10k 的真实映射，再做局域网双向吞吐测试；公网基准使用中国大陆地址，不使用 Cloudflare。

### 剩余正式审查项

| 编号 | 内容 | 优先级 | 当前安排 |
|---|---|---|---|
|11|RX Reorder 预算|P3|继续暂缓；保留安全与时序约束，不为吞吐测试盲目改动|
|18|Release Workflow 缺失|P3|等待原始仓库/用户提供真实 Workflow；不伪造文件，当前唯一 Python 错误对应此项|


V3 已部署；加载 UUID 633F5ED9-A7B0-3F88-82F3-6461F05902ED 与构建一致；专项测试全部通过（含 macOS Foundation/模拟 Keychain）。4 次手动扫描、断开后重新连接正常，未观察到扫描 DMA 残留或 Credit 泄漏；真实 STOP_SCAN、异常扫描恢复和休眠唤醒尚未覆盖。

| 编号 | 内容 | V3 状态 | 优先级 |
|---|---|---|---|
|01|自动重连认证绑定|待修|P1|
|02|RX 边界|已修，专项及正常 RX 通过|P1|
|03|CE3 Ring 边界|已修，专项通过|P0|
|04|Rekey RX 授权与代际|待修，条件性风险|P1|
|05|Wi-Fi 开关与接口状态|待修|P2|
|06|扫描监管策略|待修|P1|
|07|扫描错误分级|V3 已修，异常真机待验|P1|
|08|跨连接功率继承|待修|P2|
|09|BSS 选择事务性|待修|P2|
|10|Restart 失败|待修|P2|
|11|RX Reorder 预算|暂缓|P3|
|12|DFS App 支持|已修，专项通过，DFS AP 待验|P2|
|13|同名网络安全分类|待修|P1|
|14|原始 SSID|已修，原生测试通过，特殊 AP 待验|P2|
|15|BSS ABI|已修，专项及扫描通过|P2|
|16|Keychain 删除|已修，模拟原生测试通过，真实操作待验|P2|
|17|Makefile 依赖|待修|P2|
|18|Release Workflow 缺失|待确认原仓库|P3|
|19|日志开关|待修|P3|
|20|STOP_SCAN 所有权|V3 已修，真实 STOP 待验|P1|
|21|STOP_SCAN 超时|V3 已修，异常真机待验|P1|
|22|连接日志名称|待修|P3|
|23|扫描完成度统计|待修|P3|

V3：9/23 已修，14 项未修。R01 UserClient/WorkLoop、R02 Deferred Probe 休眠、R03 PM teardown、R04 quarantine（保留保护）、R05 rekey 交叉、R06 BSS generation、R07 MSI/INTx 为待验证风险，不计入正式问题。VHT 降级、RX discard、TX stall 为性能观察项，不放宽安全约束。

## V4 更新（第六批、第八批）

| 编号 | 当前代码状态 | 验证 |
|---|---|---|
|01|已修：版本化认证配置、严格匹配、旧配置人工确认|C++ 认证分类通过；macOS 原生迁移与真实自动重连待验|
|04|已修：交付前授权及缓存代际检查|Host RX/控制/连接/分片回归通过；真实 pair/group rekey 待验|
|08|已修：独立配置功率与每次连接计算|Host 低功率 AP → 新 AP、断开恢复通过；实际 AP 待验|
|09|已修：候选 BSS 校验后提交|Host 拒绝后状态保持、正常连接通过；原生编译待验|
|13|已修：SSID 原始字节与认证类型分组、菜单与切换一致|C++ 认证分类通过；macOS App 原生与列表操作待验|

V4 代码进度 **14/23（60.9%）**；V4 新增五项尚未完成 macOS 原生构建与真机验收。未修 9 项：05、06、10、11、17、18、19、22、23；其中 06 为 P1，05/10/17 为 P2，11/18/19/22/23 为 P3。V3 异常扫描、真实 STOP_SCAN、休眠唤醒等未验证项目继续保留。

计划：下一批 05、06；独立处理 10；随后 17、19、22、23；11 暂缓，18 待确认原仓库。不涉及 firmware 或 MacKernelSDK 修改。

## V5 更新（05、06）

| 编号 | 当前代码状态 | 验证 |
|---|---|---|
|05|已修：系统接口状态与用户 Wi-Fi 意图分离；统一有效状态，停用时取消扫描/关联并撤销授权，App 停止自动扫描、认证与错误恢复重试|Host 真实 controlAction/状态转换、RX、connection、扫描 worker 回归通过；原生接口回调、休眠及真机待验|
|06|已修：App 地区与原监管取交集；主动探测检查 DFS、NO-IR、环境及已编程功率；混合快速计划保留全覆盖并被动回退|Host regulatory、START_SCAN 报文与实际 worker 模拟回归通过；固件实际扫描行为待验|

V5 代码进度 **16/23（69.6%）**，P0/P1 正式问题代码修复完成。剩余 7 项：10、11、17、18、19、22、23。下一步独立处理 10；随后 17、19、22、23；11 暂缓，18 仍待确认原仓库。V4/V5 尚未 macOS 原生构建或真机验收，V3 未验证风险及 R01–R07 保留。详见 `REVIEW_BATCH9.md`（V5）。

## V5 原生及真机阶段性验收（用户提供日志）

- macOS 专项 8/8（ASan/UBSan）、App 本地化 4/4、Foundation/模拟 Keychain 通过；`make clean; make kext; make app` 原生构建通过，Kext `-O2`、4096 字节单函数栈帧限制及符号检查通过。malloc nano zone 提示未导致失败。
- 真机 IORegistry：`Ath10kInterfaceEnabled=Yes`、`Ath10kWiFiEnabled=Yes`、`Ath10kNetworkEnabled=Yes`、`Ath10kWMIScanPassive=Yes`、`Ath10kWMIScanQuickChannelCount=0`。仅确认新增属性及初始有效状态一致；尚不能证明连接态快速扫描、真实开关交叉、连接流量、休眠唤醒或 UUID 一致性。V4 修复已包含在该 V5 构建中，并非独立的 V4 原生构建验收。

## V6 更新（10，独立批次）

| 编号 | 当前代码状态 | 验证 |
|---|---|---|
|10|已修：终止失败返回原硬件 gate 处理，保留旧 runtime 停止状态与 DMA/PM 安全边界；记录失败诊断，允许受保护的再次终止，不重新初始化旧 runtime|Host recovery 实际方法失败注入（-O1/-O2 ASan/UBSan）、control、power、pm_registration、wmi_runtime 与 V5 专项回归通过；V6 macOS 原生构建及真实终止/rematch 待验|

V6 代码进度 **17/23（73.9%）**；剩余 6 项：11、17、18、19、22、23。下一批 17、19、22、23；11 暂缓，18 待确认原仓库。R01–R07 及此前未验收的硬件场景继续保留。详见 `REVIEW_BATCH10.md` 和 `REVIEW_V6_TEST_RESULTS.txt`。

## V6 真机网络与持续数据活动阶段性验收（用户提供日志，2026-12-11）

> 本节记录用户终端实测观察，不替代可复现的 V6 原生构建记录、加载二进制 UUID/BuildTag 核验或完整硬件压力测试。不同时间点的累计计数器只有在驱动实例未重启、计数器未清零时才可直接相减。

### 连接与 Runtime 状态

| 属性/状态 | 用户提供结果 | 结论边界 |
|---|---|---|
| `Ath10kRecoveryPhase` | `ready` | Runtime 初始化阶段报告 ready |
| `Ath10kConnectionState` | `connected-wpa2` | 驱动报告 WPA2 已连接 |
| `Ath10kPortAuthorized` | `Yes` | 数据端口授权已打开 |
| `Ath10kWMIRuntimeActive` | `Yes` | WMI Runtime 活动 |
| `Ath10kWMIRuntimeStatus` | `active-msi-worker` | MSI worker 状态活动 |
| `Ath10kDMAQuarantine` | `No` | 该次采样未处于 DMA quarantine |
| `Ath10kRecoveryDetail` | `Firmware runtime is active; waiting for app scan/connect` | 连接后仍显示等待 App scan/connect，诊断文案未随连接态刷新；不据此判定连接失败 |

Restart 专用属性 `Ath10kRestartTerminationFailed`、`Ath10kRestartTerminationFailures` 在用户 grep 输出中未出现。它们属于按需发布的诊断属性；未出现不能证明失败注入路径已在真机触发或验证。`Ath10kPMTeardownSafe` 也未提供可判读值。

### DNS、IP 与 HTTPS

- `dig baidu.com`：`NOERROR`，返回 4 条 A 记录，查询耗时 7 ms；DNS 服务器显示为 `fe80::1%9#53`。域名解析已成功。
- 指定源地址 `192.168.1.8` 的 `curl -I https://www.baidu.com` 返回 `HTTP/1.1 200 OK`。这是成功的 HTTPS HEAD 请求；`Content-Length: 0` 与 HEAD 响应相符，不表示下载内容为空。
- 网关 `192.168.1.1` ping 观察到 3/3 响应；公网 IP `1.1.1.1` 观察到 2/2 响应。两次均由用户提前中断，样本较小，不作为长时丢包率结论。
- `ping google.com` 的 ICMP 请求超时，但此前已解析出域名 IP；这不构成 DNS 失败证据，也不能单凭 ICMP 超时认定 HTTPS 不通。

### 中国大陆 CDN 下载基线

用户明确要求后续测速不使用 Cloudflare，改用中国大陆地址。已记录一次学习强国下载 CDN 测试：

| 指标 | 结果 |
|---|---|
| URL 主机 | `wirelesscdn-download.xuexi.cn` |
| Remote IP | `111.123.54.61` |
| HTTP | `206 Partial Content` |
| 下载字节 | `52,428,800`（50 MiB） |
| 用时 | `168.466766 s` |
| 平均速度 | `311,211 B/s`（约 304 KiB/s，约 2.49 Mbps） |
| 结果 | 完整下载，无本次 curl 超时 |

这是单次 CDN 路径测速，不等于无线链路最大吞吐，也不能单独定位驱动、AP、运营商或 CDN 哪一段是瓶颈。之前 Cloudflare 的超时记录仅作历史背景，不纳入后续大陆网络性能基准。

### 驱动数据计数器：223 秒观察窗口

用户在 21:29:28 和 21:33:11（CST）提供两次 IORegistry 采样，间隔 223 秒。若期间驱动实例及计数器未重置，累计增量如下：

| 指标 | 21:29:28 | 21:33:11 | 增量 |
|---|---:|---:|---:|
| `Ath10kDataTxPackets` | 129,553 | 151,398 | +21,845 |
| `Ath10kDataTxBytes` | 19,654,648 | 21,179,910 | +1,525,262 |
| `Ath10kDataRxPackets` | 143,195 | 182,657 | +39,462 |
| `Ath10kDataRxBytes` | 134,013,420 | 188,982,543 | +54,969,123 |
| `Ath10kDataRxDropped` | 364 | 364 | 0 |
| `Ath10kRxDropReplay` | 244 | 244 | 0 |
| `Ath10kRxDropFirmwareDiscard` | 98 | 98 | 0 |
| `Ath10kRxDropPort` | 4 | 4 | 0 |
| `Ath10kDataTxErrors` | 0 | 0 | 0 |
| `Ath10kDataTxPending` | 0 | 0 | 0 |

该窗口内 TX/RX 计数持续增长，所列 RX 丢弃计数没有增加，TX Errors/Pending 保持 0。这是积极的运行证据，但采样不是严格隔离的单次下载前后实验；不能将全部 RX 字节归因于该 CDN 下载，也不能据此宣称长期压力测试通过。此前监控曾观察到 Replay 计数增长；本窗口内 Replay 增量为 0，故当前应继续观察而不是关闭或放宽 CCMP Replay Protection。

当前累计 RX Dropped=364，其中已列分类 Replay=244、FirmwareDiscard=98、Port=4，三项合计 346；尚有 18 次未由这三项分类解释，需在后续完整诊断中核对统计口径。

### 网络接口归属与统计待确认

`networksetup -listallhardwareports` 显示：`en1` 名称为 `802.11ac NIC`、MAC `20:0d:b0:34:69:d3`；`en2` 名称为 `Ethernet`、MAC `3c:a0:67:c7:91:1f`。此前 `ifconfig` 显示 `en2` 配有 `192.168.1.8`，默认路由也指向 `en2`。这些信息尚不足以证明 `en2` 就是 Ath10k 接口，必须通过 IORegistry 服务树及 MAC/BSD Name 对应关系确认。此前 `netstat -ibn` 的 en2 包计数与字节统计也存在不一致现象，暂不据此判断驱动统计缺陷。

### 当前真机验收状态

| 项目 | 状态 | 说明 |
|---|---|---|
| WPA2 连接与端口授权 | 已观察通过 | IORegistry 报告 `connected-wpa2` / `PortAuthorized=Yes` |
| WMI Runtime / MSI worker | 已观察通过 | Runtime Active，状态 `active-msi-worker` |
| DMA quarantine | 采样正常 | 该次为 `No`；不等于所有异常路径已验证 |
| DNS 解析 | 已观察通过 | 百度 DNS `NOERROR` |
| HTTPS | 已观察通过 | 百度 HEAD 请求 HTTP 200 |
| 中国大陆 CDN 下载 | 单次通过 | 50 MiB 完整，约 2.49 Mbps |
| TX/RX 持续活动 | 已观察 | 223 秒窗口计数增长，所列丢弃计数未增长 |
| en1/en2 与 Ath10k 映射 | 待确认 | 不将 en2 预先认定为 Ath10k |
| 局域网双向吞吐 | 待测试 | 需先确认正确接口，再运行 iperf3 |
| 长时压力、上传、休眠唤醒 | 待测试 | 目前没有充分真机证据 |
| V6 原生构建/加载 UUID 对应 | 待确认 | V5 原生构建通过记录不能替代 V6 构建证明 |
| Restart 真实 terminate/rematch | 待测试 | Host 失败注入不等于真实 XNU/PCI 生命周期验证 |

### 下一步行动

1. 用 IORegistry 服务树和 MAC 地址确认 Ath10k 对应的 BSD 接口，解决 en1/en2 归属问题。
2. 在确认的 Ath10k 接口上运行中国大陆节点的可重复下载测试，并在严格隔离的窗口记录前后计数器；不再使用 Cloudflare 作为测速目标。
3. 在同一 LAN 的另一台设备运行 iperf3，分别测 TX 与反向 RX，分离无线链路和公网/CDN 路径。
4. 继续观察 Replay 与所有 RX drop 子分类增量；保持 CCMP Replay Protection，不因累计计数直接放宽安全检查。
5. 完成上述基线后再评估 AMPDU/AMSDU、RX batch 等性能参数；当前不改动已工作的连接、CCMP、TX/RX 核心路径。
6. 代码任务继续按 17、19、22、23 推进；18 先确认原仓库 CI 文件来源；11 维持暂缓。



## V7 更新（17、19、22、23）

基线：`Ath10kMac_review_fixed_v6_progress_updated.zip`。按用户确认，仅推进正式审查项 17、19、22、23。问题 18 等待原始仓库 Workflow；问题 11 继续暂缓。未修改 firmware、MacKernelSDK、监管数据库、Control ABI、驱动版本、BuildTag 或默认构建参数；未修改 CCMP Replay、WPA2、TX/RX 核心数据路径。

| 编号 | 当前代码状态 | 实施内容 | 验证边界 |
|---|---|---|---|
|17|已修|Makefile 增加 `-MMD -MP`；C/C++ 编译规则生成与对象对应的 `.d` 文件；`DEPS := $(OBJS:.o=.d)` 并 `-include $(DEPS)`。保留现有显式依赖和 firmware header 生成顺序；自动依赖覆盖新增/传递头文件，`-MP` 避免被删除头文件使 make 在依赖解析阶段立即失败。|静态检查和独立 make/clang++ fixture 通过：首次构建生成 depfile、修改头文件触发对象重编译、缺失头文件不会报 `No rule to make target`。Linux 环境未执行 macOS Kext 构建。|
|19|已修|新增 `ATH10K_LOG_RAW_AT(level, fmt, ...)`，保留原始格式字符串，同时统一经过 `ATH10K_DEBUG_LOG` 编译开关和 `ATH10K_DEBUG_LEVEL` 过滤。将 425 处直接内核 `IOLog` 调用迁移到该宏：Error 170、Warn 27、Info 162、Verbose 66；`src/kext/Ath10kDebug.hpp` 是唯一保留实际 `IOLog` 的封装位置。|日志开关测试覆盖 `DEBUG_LOG=0` 及 `DEBUG_LOG=1` 下 level 1/2/3，输出次数符合级别门控；静态检查确认无绕过封装的直接 `IOLog`。App 的 `NSLog` 不属于 Kext `DEBUG_LOG` 开关。|
|22|已修|Kext 连接生命周期事件统一使用 `Ath10kMac: [connection] <event>` 分类；App 唤醒连接相关日志使用 `Ath10kConnectivity: [connection] <event>`。覆盖 association、WPA2 port authorization、EAPOL、rollback、disconnect、CSA、peer/security indication、TX watchdog 和 wake scan。只规范事件标签，不改变状态机或日志字段语义。|新增日志命名契约测试检查所有关键事件标签；未执行 macOS unified log/真机采集验收。|
|23|已修|`Ath10kScanPlan.hpp` 新增基于相同 regulatory/mode/band/active 条件生成 planned mask、mask popcount、planned/visited 交集、coverage percent 和 complete helper。`WMIScanState` 保存本次 `plannedMask`；WMI channel-visit event 更新 `visitedMask`。新增 IORegistry：`Ath10kWMIScanPlannedMask`、`Ath10kWMIScanObservedPlannedMask`、`Ath10kWMIScanPlannedChannelCount`、`Ath10kWMIScanVisitedPlannedCount`、`Ath10kWMIScanCoveragePercent`、`Ath10kWMIScanCoverageComplete`、`Ath10kWMIScanCoverageStatus`。覆盖状态区分 not-started、pending、in-progress、complete、partial、failed、cancelled、no-legal-channels、not-planned。|WMI scan ASan/UBSan 测试覆盖 full/quick、2.4/5 GHz、active/passive mask 与现有 channel count 一致、越界/非计划 visited 不计入覆盖、部分/完整/失败/取消/无合法信道状态。`Ath10kWMIScanSucceeded` 与 coverage complete 保持独立；旧 `Ath10kWMIScanAllChannelsObserved` 仍表示固定物理信道表全覆盖，未改变旧语义。真实固件 channel event 行为仍需 macOS 真机确认。|

### V7 自动化验证结果

- `CXX=clang++ ATH10K_HOST_TEST_OPT=-O0 sh tests/run-review-fixes.sh`：PASS。9 个 C++ 专项目标 `app_wire`、`rx_pipeline`、`wmi_scan`、`network_rx`、`control`、`connection`、`fix085`、`regulatory`、`recovery` 全部通过 ASan/UBSan；App localization 4/4；Makefile dependencies 2/2；logging contract 2/2；scan coverage contract 3/3；DEBUG_LOG 四配置矩阵通过。Linux 跳过 macOS Foundation/Security `app_ssid`。
- `python3 -m unittest discover -s tests -p 'test_*.py' -v`：56 项中 55 项通过，1 项错误为原始 `.github/workflows/ath10kmac-release.yml` 不存在（问题 18）；未修改该测试、未创建伪造 workflow。`test_version_sync` 3/3 通过；版本检查改为识别新的日志封装调用，不改变产品版本。
- `CXX=clang++ sh tests/run-maintenance-tests.sh`：PM trace、station maintenance、CSA 三项通过；命令在 300 秒执行上限处被终止，后续目标未完成，故不宣称 maintenance suite 全部通过。
- 未运行完整 `tests/run-tests.sh` C++ 全套；未运行 V7 macOS Kext/App 原生构建、加载 UUID 校验或真机扫描覆盖属性检查。

### V7 文件范围

修改：`Makefile`、`src/kext/Ath10kDebug.hpp`、`src/kext/Ath10kPCIDevice.cpp`、`src/kext/Ath10kNetwork.cpp`、`src/kext/Ath10kUserClient.cpp`、`src/kext/Ath10kPower.cpp`、`src/kext/Ath10kScanPlan.hpp`、`src/kext/Ath10kWMI.hpp`、`app/Main.mm`、`tests/run-review-fixes.sh`、`tests/test_wmi_scan.cpp`、`tests/test_version_sync.py`。

新增：`tests/test_debug_log.cpp`、`tests/test_makefile_dependencies.py`、`tests/test_logging_contract.py`、`tests/test_scan_coverage_contract.py`、`REVIEW_V7_BATCH17_19_22_23.md`、`REVIEW_V7_TEST_RESULTS.txt`。

### 后续安排

1. 在 macOS 上运行 `make clean; make kext; make app`，检查 Kext 符号、加载 UUID/BuildTag，并确认 `DEBUG_LOG=0` 不输出 Kext 调试日志、`DEBUG_LOG=1` 与 `DEBUG_LEVEL` 行为符合预期。
2. 真机扫描后检查新增 `Ath10kWMIScan*Coverage*` 属性，分别验证 initial-fast、connected-fast、manual-full；覆盖率表示 firmware 上报的计划信道访问事件，不等同于发现 AP 数量。
3. 继续确认 en1/en2 与 Ath10k 的真实映射，完成 LAN 双向 iperf3 和中国大陆 CDN 重复测速。
4. 问题 18 等待真实原始 Workflow；问题 11 继续暂缓。V7 代码修复 21/23（91.3%），不代表最终发布验收完成。

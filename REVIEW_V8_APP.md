# V8 App 功能更新与验收（2026-12-12；V8.2 已构建运行，V8.3 开发中）

## 范围与基线

基于用户上传的 V7 `Ath10kMac.zip`；V8–V8.3 为 App 更新，Kext、Firmware、MacKernelSDK、Control ABI 1、1.0.0 版本与 BootFix-B.3b BuildTag 不变。**不再安排性能基准测试**，保留历史结果，不把 RX Reorder 预算（11）等优化标记为完成。长时间睡眠及第三轮后续睡眠按此前指示暂缓。实时网速只是被动读取正常业务字节计数，不生成流量，不是测速。V8.3 新增的 Ath10k Wi-Fi 开关只控制驱动用户意图，不替代 macOS 网络接口开关。

## 已实现（源码）

| 编号/范围 | 实现 | 验收 |
|---|---|---|
| 用户 UI 请求 | 菜单栏保存/附近网络及设置页列表去掉加密类型文字；锁形图标、原始 SSID、安全类型绑定、支持性判断不变；同名冲突附信道及 BSSID 尾部 | 静态契约通过，原生 UI 待验 |
| 用户实时网速请求 | 设置页复选框默认关闭、NSUserDefaults 持久化；菜单栏单行仅显示 ↓ 下行，最小 KB/s，较大值 MB/s/GB/s；读取当前 UserClient 对应 Ath10k 服务的 64 位 RX 累计字节数，约 1 秒采样；断开、重启、计数回退、缺失采样及 >5 秒间隔重建基线 | C++ ASan/UBSan、静态契约通过；V8.2 构建运行已由用户确认，速率行为仍待功能验收 |
| 20/21 扫描取消 | App 发起的扫描期间 Scan 按钮变为 Cancel；使用已有 Scan index=1，等待 Status terminal；不把取消请求当作完成，拒绝使用取消/失败的部分结果自动连接；记录 driver-cancelled/failed，保留内核 STOP_SCAN 的 DMA/Credit/超时策略 | wire/scan/静态契约通过；真实 STOP_SCAN 取消及超时仍待验 |
| 22/26 连接诊断 | App 连接/断开请求返回码、完成、授权、link-down、自动重连、Restart 请求返回码，统一 [connection] 分类；V8.3-app build stamp | Host/静态契约通过，真机日志待验 |
| 28 凭据诊断 | Keychain read/update/add/delete 实际 OSStatus；不打印密码、SSID、PMK 或密钥；保留原 Keychain 查询、保存及删除策略 | 上次日志 secd -34018 不足以确定最终 SecItem API 返回值；修复方案待真机取证，未标记解决 |
| Wi-Fi 独立开关（24） | V8.3 新增“启用 Ath10k Wi-Fi”，读取匹配设备的 `Ath10kWiFiEnabled`，调用现有 ABI `WiFiEnabled`，与 macOS 接口状态分离 | 静态契约新增；原生构建及真机开关验收待做 |
| 工程 | README 中英文当前候选版及界面说明更新，移除不存在的旧文档链接；测试整合入 run-review-fixes.sh / run-tests.sh | 完成源码更新 |

速率为驱动累计已接收字节差除以实际经过时间；并非 PHY 速率、互联网测速或全系统流量。驱动维护发布约每秒一次，读数可随计数发布节奏波动；无有效样本显示 —。关闭复选框后不再读取速率计数。V8.2 状态栏仅显示单行下行速率。

## V7 真机验收记录（用户此前上传/粘贴）

- 基础联网、三种扫描模式（22/22、22/22、26/26，覆盖均 100%）；manual-full 实际覆盖 DFS 52/56/60/64，不等于 DFS AP 连接验收。
- en2 down/up：InterfaceEnabled 与 NetworkEnabled 同步、WiFiEnabled 保持 Yes，PortAuthorized/LinkUp 正确撤销及恢复。
- 两次睡眠后重新联网；首次 pmset 132 秒、WakeTime 1.473 秒，网关 4/4；第二次驱动代际变化、en2 路由、网关 3/3。旧实例 DMA 安全释放尚未取证，第三轮与长时间睡眠暂缓。
- 手动断开/重连：PortAuthorized No→Yes，Peer maps/unmaps 3/3→6/3，PeerCount 0→3，DMA quarantine No，TX errors/pending 0，网关 en2 5/5；连续断开等待期是否完全没有自动重连缺少精确时间线。
- V7 reconnect 日志第 25、778 行两次 secd -34018，实际 App SecItemUpdate 返回码未知；V8 增加不含秘密的诊断。

## 验证及阻塞

- Linux Clang C++ ASan/UBSan：十个专项目标（app_wire、traffic_rate、rx_pipeline、wmi_scan、network_rx、control、connection、fix085、regulatory、recovery）均有独立通过记录；本轮又单独重跑 control、wmi_scan、recovery、fix085、regulatory 通过。`run-review-fixes.sh` 单次运行在工具时间限制前未能完整结束，不能将其标记为一次完整通过。
- 当前 Python 全量发现 62 项：61 通过，唯一错误仍为 `test_release_requires_host_regressions` 找不到上传源码中不存在的 `.github/workflows/ath10kmac-release.yml`。本轮 App 本地化 4/4、V8.3 App 静态契约 6/6 通过。未伪造 Workflow，未跳过测试。
- 用户已确认 V8.2 App 原生构建并运行成功。当前工作副本已推进至 V8.3，新增 Wi-Fi 开关尚未在 macOS/Xcode 原生编译或真机交互验收。
- 正式代码审查仍 21/23；现有真机验收统计仍 15/34，App 源码实现不等同于真机通过。

## 本机部署（仅 App）

从源码根目录执行 `make app`。先保存工作并退出当前 Ath10k Connectivity（可能暂时断网），备份已安装 App，再用 `ditto` 安装新构建 App 到 `/Applications/Ath10k Connectivity.app`，打开它。无需替换当前已加载 V7 Kext、无需为 App 更新重启系统。App 仍沿用原构建脚本 ad-hoc 签名。确认构建标签：

```sh
/usr/libexec/PlistBuddy -c 'Print :Ath10kAppBuildTag' '/Applications/Ath10k Connectivity.app/Contents/Info.plist'
```

V8.3 期望 `V8.3-app`。

## 真机功能验收（非性能测试）

1. 查看三个网络列表无加密方式文字；锁形图标仍在，安全不支持网络不能绕过验证；同名网络仍分开。
2. 勾选菜单栏网速显示，正常使用网络观察单行 ↓ 下行数值刷新；关闭后只剩图标；退出重开确认显示偏好保留。最小单位为 KB/s。无需 iperf3、下载大文件或公网基准。
3. 断开、重连，验证速率不出现跨实例/计数重置产生的虚高数值；未连接显示 —，连接且无流量显示 0.0 KB/s。
4. 设置页点 Scan 后立刻点 Cancel，等待驱动终止；再扫描确认恢复。检查 `WMIScanCancelRequested`、`WMIScanStopSubmitted`、`WMIScanStopConsumed`、`WMIScanStopCreditReturned`、`WMIScanTerminal`、`WMIScanStatus`、`WMIScanCoverageStatus`。如果扫描抢先自然完成，取消请求成功不证明 STOP 命令已提交；需另一次真实取消。不要人为制造 DMA 或固件异常。
5. V8.3 关闭/打开 Ath10k Wi-Fi 开关时，检查 `Ath10kWiFiEnabled` 变化且 `Ath10kInterfaceEnabled` 不被该开关改写；macOS 接口关闭时不得启动扫描，接口恢复后应能恢复扫描。
6. 保存网络/重连后采集 `process == "Ath10kConnectivity" AND (eventMessage CONTAINS "[connection]" OR eventMessage CONTAINS "[scan]")` 日志，确认 Keychain API 最终状态。非零实际返回再按原因排查，避免误删条目。

## 剩余功能顺序

1. V8.2 已由用户确认构建运行；V8.3 需重新原生构建并验收新 Wi-Fi 开关；28 Keychain 真实返回码与凭据持久化、01 自动重连认证绑定；20/21 真机 STOP_SCAN 正常/超时证据。
2. 24 独立 Wi-Fi 开关已进入 V8.3 源码，待原生验收；25 PM 历史诊断持久化；26 Restart 失败和恢复耗时诊断；27 扫描诊断命名。
3. Pairwise/Group Rekey，跨 AP 功率及失败事务性，DFS AP（有合适 AP 时），R01–R07 风险审查及功能回归。
4. 18 原始 Workflow 来源待确认；真实发布包与文档验收。性能测试不再执行；11 保留为未做/不在当前范围，不能计为通过。

# V5 — 05、06 代码修复

基线：用户提供的 V4 `Ath10kMac.zip`，原始 ZIP 未修改。仅处理 REVIEW_STATUS 计划中的 05、06；不改 firmware、MacKernelSDK、regulatory 数据库、公开 Control ABI 1、驱动版本、BuildTag、默认构建参数。未修 10、11、17、18、19、22、23。

## 05 — Wi-Fi 开关和接口状态

- `_networkEnabled` 仅记录系统接口启用，`_wifiEnabled` 独立记录用户控制意图（默认 true）；`networkEnabled()` 为两者交集。接口回调与控制处理共用 `setNetworkEnabled`，依赖 IOEthernetController 原有 WorkLoop gate；原生回调串行性仍须验收。
- 禁用任何一方：撤销关联授权、标记正常取消、请求取消活动扫描、降链路、清理 RX/TX 队列。未改变已有 CE/DMA/STOP_SCAN 所有权和 disconnect 状态机。快速重新启用不能恢复待取消关联；取消期间阻止 RX 交付和用户态安全操作。允许所有者在活动 runtime 的断开过程中更改 Wi-Fi 意图；电源阻断及所有者检查保留。启动的被动首次扫描保留接口尚未启用的兼容路径，但用户意图关闭时不得启动。其他扫描/连接要求有效网络启用；取消请求保留。
- Status flag 1024 保持有效网络状态含义，新增 IORegistry `Ath10kInterfaceEnabled`、`Ath10kWiFiEnabled`、`Ath10kNetworkEnabled`，不变更 ABI。用户意图仅在同一驱动实例内保存，不新增持久化，也不改变 Restart/rematch（10 独立处理）。
- App 手动/自动扫描、自动重连、手工连接和 wake 扫描检查有效状态。禁用时停止本地 WPA2 协商并擦除临时状态，不因正常关闭发起恢复重启。现有 App 没有直接调用 WiFiEnabled 的独立开关控件，本批未新增界面开关；测试通过原控制操作及系统接口验证。恢复启用后可重新扫描/连接，不承诺在每种外部切换情况下自动重连。

## 06 — 监管扫描

- App locale 不再替换原 country。`scanCountry` 只用于 scan policy 副本，与 host country、board country、firmware band bounds 和 ceiling 取交集；未知 locale 保留基线。连接监管和固件基础 SCAN_CHAN_LIST 不修改。
- `regulatoryScanPower` 区分 passive/active；主动必须通过 initiate 约束，独立排除 DFS，检查 NO-IR、室内/室外等现有规则。无 policy 时禁止主动构造。START_SCAN 无逐信道功率覆盖，若主动许可低于已编程的基础信道描述符功率，则不得主动扫描该信道。
- START_SCAN 全局 active/passive 标志：只有快速计划所有合法被动信道均可主动探测才使用主动；否则整次快速扫描保持被动，以保留双频覆盖，不拆多条 WMI 事务。记录 `activeProbe`，实际报文、提交/完成日志及 Passive 诊断一致。默认 world 部分场景将被动回退，速度和 AP 发现待真机确认；初始和手工全扫描仍被动。无合法信道继续走原可恢复失败路径，不获取 DMA/credit。第 23 项扫描完整性统计未修改。

## 实际 Host 验证

Linux Clang ASan/UBSan：`app_wire`、`rx_pipeline`、`wmi_scan`、`network_rx`、`control`、`connection`、`fix085`、`regulatory` 八个专项目标分别以 -O0 重新编译运行成功。首次默认 -O1 专项运行前五项目通过，后续编译超时；最终八项目通过系独立运行，非默认脚本一次完成。新增用例覆盖真实 controlAction/setNetworkEnabled 的交叉切换、关闭时取消和 EAPOL 拒绝、重新启用不恢复旧连接、world/US/BR/board/fw/DFS 限制，遍历地区并核对 active 报文信道。真实扫描 worker 模拟验证 world+US 双频 20 信道被动回退、2.4GHz 11 信道主动报文，以及 Wi-Fi 关闭时无 START_SCAN/credit/DMA 取得。

Python 49 项：48 通过，1 错误为基线缺少 `.github/workflows/ath10kmac-release.yml`（18），未添加伪造文件或修改原测试断言。本地化 4/4 通过；真实控制方法 Host 16KB 线程栈探测通过（-O0 最大静态帧 2328 bytes；-O2 1560 bytes，非原生内核测量）。未执行完整 C++ 套件或 macOS Foundation、App、Kext 原生构建、真机测试。所有涉及 firmware 行为的结论限于 host 生成报文/模拟控制流程。

## macOS 本地验收建议

1. 备份 V3/V4 源码及 EFI Kext，使用配套 V5 App/Kext。运行 `CXX=clang++ sh tests/run-review-fixes.sh`（较慢环境可先用 `ATH10K_HOST_TEST_OPT=-O0 CXX=clang++ sh tests/run-review-fixes.sh`），然后 `make clean`、按原参数 `make kext`、`make app`，部署核对加载 UUID。
2. 使用实际网络服务接口的启用/禁用，及已有授权控制客户端的 WiFiEnabled 操作（0/1）验证两种状态交叉切换，观察三个新诊断属性；关闭时扫描、连接、授权/数据必须被阻止，等待取消完成，再启用重新扫描/连接。不要制造硬件异常，不强制跳过 teardown。
3. 分别进行正常首次、手工全扫描、连接态快速扫描；核对 `Ath10kWMIScanPassive`、`Ath10kWMIScanQuickChannelCount`、WMI START_SCAN 日志及两频段 AP 可见性。按实际国家/地区合法配置，不人为扩大监管；默认 world 下被动回退属预期。检查扫描取消、正常流量和休眠恢复。
4. V4 认证迁移、Rekey、功率恢复及 V3 STOP_SCAN/休眠待验事项仍需覆盖。不要将 host 测试通过等同于硬件发布验收。

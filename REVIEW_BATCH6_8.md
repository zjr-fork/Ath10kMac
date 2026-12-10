# V4 — 第六批（01、04、13）和第八批（08、09）

基于 `Ath10kMac_review_fixed_v3.zip`，新增 `REVIEW_STATUS.md` 记录全部问题、V3 验收、V4 更新和后续事项。未修改 firmware、MacKernelSDK、控制 ABI、驱动版本、BuildTag、默认构建参数。未修改未获授权的其它问题。

## App（01、13）
- 按原始 SSID 字节及认证类型（Open、WPA2-PSK CCMP、WPA2-PSK CCMP/TKIP group、Unsupported）区分扫描条目，保留同类信号排序、DFS 校验和 BSS 边界校验；刷新、菜单、延迟切换与自动重连按同一身份匹配。
- 使用 NSUserDefaults `Ath10kNetworkProfiles` 保存 version=1、ssid（NSData）、security 的版本化记录。旧配置无法证明原认证类型，作为 Unknown 读取；不能自动重连，用户需手动选定正确网络并成功连接后确认。保留原 Keychain 服务/账户及 V2 删除错误处理，手工连接时原密码仍可读取。
- 为兼容既有 Keychain 身份及优先级规则，同一原始 SSID 仍保存一份已确认配置；显式成功连接另一认证类型并启用记忆时替换该 SSID 的已确认类型，不自动迁移到不同认证类型。Open 不读取密码；同名不同认证网络显示为独立行，旧配置及认证不匹配条目的“连接”不可用，但仍可调整优先级或忘记（在范围内）。首次写入新版配置后移除旧默认项；回退 V3 需重新保存网络，原 Keychain 密码不变。此项为刻意的安全兼容策略。

## Kext（04、08、09）
- RXBatch 与 defrag 记录独立 RX key epoch；密钥更新开始、授权完成及终止清理推进该代际。最终交付拒绝不再属于当前代际的数据，逐 MSDU 检查端口授权；保留 EAPOL 正常接收、原有 PN/密钥验证和完成时缓存清理。没有改变公开的 securityGeneration 语义，未改变实际固件 DMA 到达时序；真实硬件 Rekey 仍须验证。
- 新增 `configuredPowerHalfDbm` 与当前 `txPowerHalfDbm` 分离。连接按配置上限和现有监管/AP 限制重新计算，断开恢复配置值，保留运行时 radio/CSA 约束。新增只读 IORegistry 诊断 `Ath10kConnectionConfiguredPowerHalfDbm`（半 dBm）。
- BSS 候选结构只携带选择、监管、能力、速率等元数据，不复制整个 ConnectionState、队列或密钥。校验成功后统一提交；拒绝仅更新错误诊断，不覆盖关联配置或控制所有者。候选结构编译期 <=1024 字节；原二次 BSS 校验及 DMA/Runtime 恢复行为保持不变。

## 测试
实际 Linux Clang 17 ASan/UBSan：app_wire、rx_pipeline、wmi_scan、network_rx、control（含拒绝后状态保持及 epoch）、connection（含功率恢复）、fix085（原有能力/CSA/分片），全部通过（分别运行并核对返回值）。本地化 4/4 通过。生产控制方法模拟环境 O2 栈探测通过（额外编译的 controlAction 静态帧 1544 字节，非 macOS 原生测量）。Python 全量 49 项 48 通过，1 项错误为原 V3 缺失 `.github/workflows/ath10kmac-release.yml`，未伪造或修改断言。未执行全量 C++ 套件。新增 Foundation 测试代码已纳入原 `app_ssid`，Linux 无法运行；未编译 macOS Kext/App。用户需执行原生测试及真机验收，不宣称全量发布验收通过。

## 本地验收
1. 备份 V3 项目和当前 EFI Kext，测试 V4 App/Kext 配套版本。
2. `CXX=clang++ sh tests/run-review-fixes.sh`；`make clean`；使用原有参数 `make kext`、`make app`。部署后 UUID 比对。
3. 首次连接手动选择原 WPA2 网络（保留 Remember 选项），成功后再次启动 App 检查重连；检查同名不同认证类型条目区分、忘记网络和非 UTF-8 SSID 行为。旧配置在人工确认前不自动连接属预期行为。
4. 观察正常数据收发、AP 正常密钥更新及休眠恢复；无需制造异常帧或硬件错误。观察连接状态、PortAuthorized、SecurityGeneration、RX Drop、WMI/DMA 状态。
5. 如有不同正常测试 AP，检查连接、断开、再次连接时配置功率及实际功率是否符合既有监管上限。检查普通不可连接网络被拒绝后可正常选择另一网络。

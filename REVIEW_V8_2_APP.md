# V8.2 App：仅显示实时下行速度

## 用户要求
- 移除状态栏上传速度，仅保留实时下行速度。
- 状态栏改为 Wi-Fi 图标旁单行显示，减少占用宽度。
- 最小单位为 KB/s，不显示 B/s；较大值使用 MB/s、GB/s。

## 修改
- 设置项文案改为“在菜单栏显示 Wi-Fi 实时下行速度”，沿用 `Ath10kShowTrafficRate` 偏好键，保持用户原有开关状态。
- 状态栏只绘制 `↓ n.n KB/s`，不再绘制上传值，也不再读取 `Ath10kDataTxBytes`。
- 采样器只保留 RX 64 位字节计数；继续按驱动 Registry ID 采样，处理实例变化、计数器回退及长采样间隔。
- 低于 1 MB/s 时统一显示 KB/s，最低显示 `0.0 KB/s`；不显示 B/s。
- App BuildTag 更新为 `V8.2-app`；Kext/Firmware/Control ABI 不变。

## 验证
- 下载速率 C++ 单元测试通过 ASan/UBSan，覆盖驱动代际、计数器回退、采样间隔、时钟异常及 64 位计数器。
- App 静态契约测试 5/5、本地化测试 4/4、版本同步测试 3/3 通过；契约要求无 TX 计数器读取、无上传速度字段、单行状态栏绘制和 KB/s 最小单位。
- 完整 Python 测试发现 61 项，其中 60 项通过；唯一错误仍是原有 Release Workflow 文件缺失（`.github/workflows/ath10kmac-release.yml`），与本次 App 修改无关。
- 用户已确认 V8.2 App 在 macOS 原生构建并运行成功；状态栏速率刷新细节、设置偏好持久化和跨驱动实例行为仍需独立功能验收。

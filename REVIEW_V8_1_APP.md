# V8.1 App：网速显示修正

用户已部署 V8-app，反馈网速不能正常显示，并要求上传与下载上下排列。未提供具体显示值或采样日志，无法确定真机唯一根因。

## 修正

- 使用打开 Ath10kPCIDevice 时记录的 Registry ID，每次采样按 ID 重新匹配该设备，验证 ID 并释放临时 service 引用；不依赖 BSD 接口名，也不读其他 NIC。
- 网速采样由驱动 Status 的 active/link/network enabled 位控制；菜单绘制不再依据 App session 清除采样基线。断开、恢复、重开设备、计数重置等仍重建基线。
- Wi-Fi 图标右侧绘制双行模板图像，上传 ↑ 在上、下载 ↓ 在下；保留原生状态栏按钮及菜单，适配系统图标颜色，关闭时恢复单图标。
- `[traffic]` 日志：`sample-ready` 表示得到可计算的样本；`counter-read-failed reason=1/2/3/4` 分别为设备不存在/ID 不匹配或读取失败/RX 计数不可读/TX 计数不可读；`counter-read-recovered` 表示计数恢复可读。只在状态变化时输出，不包含凭据。
- 保持默认关闭和已有偏好，不进行主动测速，不修改 Kext、固件、ABI、加密类型隐藏或扫描取消功能。

## 验证

Linux Clang ASan/UBSan 速率计算测试通过，App 源码契约 5/5，中英文本地化 4/4。没有 macOS SDK，未执行原生 Cocoa 编译与状态栏实际渲染验收。

## 部署及检查

`make app`，退出旧 App 后备份并安装 `build/Ath10k Connectivity.app`，重新启动。Info.plist `Ath10kAppBuildTag` 应为 `V8.1-app`，Kext 仍为 BootFix-B.3b。打开网速开关，正常使用网络观察数值；无需主动测速。如仍异常，采集：

```sh
log show --last 5m --info --debug --style compact --predicate 'process == "Ath10kConnectivity" AND eventMessage CONTAINS "[traffic]"'
ioreg -r -c Ath10kPCIDevice -l -w0 | grep -E 'Ath10k(DataRxBytes|DataTxBytes|EthernetLinkUp|PortAuthorized)'
```

# ZTE F7615UV3b 机型说明

F7615UV3b（中兴 ZXHN F7615UV3b，中国联通 FTTR Wi-Fi 6 主网关，HW V3.0，`vid=63`）与 F7015TV3、F7005MV3 共用同一套 ZWRT 定制固件功能、补丁和发布版本。它和前两个型号最大的区别是：**这是带 Wi-Fi 的机型**，板载 MediaTek MT7916（Wi-Fi 6，DBDC，双 PCIe HIF），所以固件会启用完整的无线协议栈，而 F7015TV3 / F7005MV3 是无 Wi-Fi 机型。

共享功能、当前固件下载与校验值、完整版本记录、相对上游的改动见仓库根目录的 [README](../../README.md)；编译步骤见 [编译说明](../BUILD.md)。

> **状态：测试 / 未实机验证。** 上游 ZWRT 把该机型标为“测试中”，本仓库只完成了配置生成、编译和镜像内容检查，**没有在 F7615UV3b 真机上刷机验证**。固件按上游设备定义编译，Wi-Fi、光口和分区环境变量都需要实机确认后才能当稳定版使用。

## 机型配置

| 项目 | 值 |
| :--- | :--- |
| 目标配置 | `config/zwrt-f7615uv3b-openclash-myos.config`，`CONFIG_TARGET_PROFILE="DEVICE_zte_f7615uv3b"` |
| 机型补丁 | `patches/0001-f7615uv3b-u-boot-writable.patch` |
| 无 Wi-Fi 名单 | 共享 `patches/0002-myos-no-wireless.patch`，**不包含** `f7615uv3b`，本机型按带 Wi-Fi 处理 |
| 发布文件名 | `zwrt-f7615uv3b-openclash-myos-<版本>-sysupgrade.bin`、`…-initramfs.itb` |

三个型号共用同一批功能补丁和同一版本号；构建时分别使用各自的 `.config` 和产物名，具体见 [编译说明](../BUILD.md)。

## 硬件

| 项目 | 值 |
| :--- | :--- |
| SoC | ZX279133（`133s` 安全启动，双核 Cortex-A53）+ NPU |
| 内存 / 闪存 | 512 MiB DDR（其中 32 MiB 为 Wi-Fi WOE offload 预留）/ 256 MiB SPI-NAND |
| 无线 | MediaTek MT7916 DBDC Wi-Fi 6（双 PCIe HIF `0x7906` / `0x790a`），开源 `mt76`（`kmod-mt7915e`） |
| 网口 | 1× 2.5G（RTL8221B / RTL8226B 或 ZTE ZX279051，MDIO0 PHY1 自动识别）+ 3× 1G |
| USB | 双 USB |
| 光口 | 多制式 10G PON（GN28L97 等多 BOSA 自适应，XG-PON / GPON / XGS-PON / 1G-EPON / 10G-EPON） |
| 指示灯 | 前面板 LAN1..LAN4 GPIO LED（`gpio4.2`..`gpio4.5`） |
| 下行 FTTR | **mini-OLT 下行口尚未适配**（上游明确标注） |

### Wi-Fi 说明

- 无线校准数据保存在只读 `wlan` 分区（2 MiB @ 0x700000，4 KiB JFFS2 0x7916 caldata），由 `zte-wlan-caldata` 在启动时提取；另有备份校准在 `parameter tags` / `usercfg`。**这些分区任何时候都不要擦写**，丢失校准会导致无线不可用或性能异常。
- 镜像启用了上游为该机型定义的全部无线包：`wifi-scripts`、`wireless-regdb`、`iw`、`kmod-mt7915e`、`kmod-mt7916-firmware`、`wpad-openssl`、`zte-wlan-caldata` 以及 `prplmesh` / `prplmesh-helper`（EasyMesh），并由 `make defconfig` 自动补齐 `kmod-cfg80211`、`kmod-mac80211`、`kmod-mt76-core`、`kmod-mt76-connac`、`hostapd-common` 等依赖。
- `iwinfo` CLI 在本套配置里未单独启用；LuCI 无线页面依赖的 `rpcd-mod-iwinfo` / `libiwinfo` 由主题与 Vantage 拉入，已包含在镜像里。
- MYOS-NEW r12 主题对 F7615UV3b 的判断：该型号不在 `model_has_wireless()` 的 no-wireless 名单里，主题会检查 `/sys/class/ieee80211`，有无线硬件时按带 Wi-Fi 机型显示 Wi-Fi 卡片和无线状态，不再强制 `wireless_supported=false`。
- 上游设备定义里的无线驱动为 `mt76` / `kmod-mt7915e`（非树外闭源 `mtwifi`）；Wi-Fi 7 / 更高规格不适用本机型。

## 分区布局

| MTD | 分区名 | 起始偏移 | 大小 | 属性与说明 |
| :--- | :--- | :--- | :--- | :--- |
| `mtd0` | `u-boot` | `0x00000000` | `3 MiB` | 只读保护；本仓库的 `0001` 补丁让它对系统可写，仅用于在内存版里 `saveenv` |
| `mtd1` | `others` | `0x00300000` | `2 MiB` | 只读，严禁擦除 |
| `mtd2` | `parameter tags` | `0x00500000` | `2 MiB` | 只读，严禁擦除（含 `TAGH0201` 与 `bob_GN28L96_gpon.bin` 光校准） |
| `mtd3` | `wlan` | `0x00700000` | `2 MiB` | 只读，严禁擦除（含 MT7916 校准与备份 `paramtag`） |
| `mtd4` | `usercfg` | `0x00900000` | `8 MiB` | 只读，严禁擦除（含备份校准） |
| `mtd5` | `preplugin` | `0x01100000` | `6 MiB` | 只读，严禁擦除 |
| `mtd6` | `kernel` | `0x01700000` | `16 MiB` | 可写，原厂 `kernel1` 起点（裸 FIT `config-1`） |
| `mtd7` | `ubi` | `0x02700000` | `216 MiB` | 可写，动态 `linux,ubi`（`rootfs` + `rootfs_data`） |
| `mtd8` | `bbt_reserved` | `0x0ff00000` | `1 MiB` | 只读，严禁擦除（闪存尾部坏块表保留区） |

> ⚠️ **不要套用 F7005MV3 的 `0x00700000` kernel 偏移。** F7615UV3b 的 kernel 从 `0x01700000` 开始，前 23 MiB 是只读保护区，闪存尾部还有 1 MiB 的 `bbt_reserved`，都不允许擦写。新旧分区布局不兼容：**当前要求设备已是这套 `16 MiB kernel @ 0x1700000 + 216 MiB ubi @ 0x2700000` 布局**，首次刷机必须走 TTL + TFTP 流程并在 U-Boot 里保存分区环境变量。

## 刷机

### 已经从 ZWRT 升级 F7615UV3b

确认设备已经是上表的分区布局后，在 LuCI 上传 `zwrt-f7615uv3b-openclash-myos-v4.9-sysupgrade.bin`（建议保留配置）。

### 原厂固件首次刷入

需要 TTL 串口 + TFTP，流程是：备份只读分区 → TFTP 引导 `…-initramfs.itb` 进内存 → 在内存版里格式化 `ubi` 并 `sysupgrade -n` 正式包 → 重启时打断进入 U-Boot，设置并保存 `mtdparts` 和 `bootcmd`。完整步骤、分区保护红线和环境变量命令见 [FLASH-TTL.md](FLASH-TTL.md)。

> ⚠️ **`initramfs.itb` 只能通过 TFTP/U-Boot 引导进内存，绝不能通过 LuCI / `sysupgrade` 刷写。** 本仓库 v4.2 起已拒绝原始 FIT/initramfs。

## 已知限制

- **上游标注测试中，未实机验证**：本仓库仅完成编译与镜像内容检查，刷机风险需自行评估。
- **FTTR 下行 mini-OLT 未适配**：上游设备定义未实现下行 FTTR 子网关侧接口，本固件只覆盖主网关本体的路由/光口/Wi-Fi 功能。
- **Wi-Fi 未实机验证**：MT7916 驱动、校准提取和 EasyMesh 组件已编入镜像，但无实机验证记录；如无线不工作，先看 `dmesg | grep -i mt76`、`ls /sys/class/ieee80211`、`iw dev`，并确认没有误擦 `wlan` 分区。
- **U-Boot 环境变量可能被自愈重置**：上游提示实机 U-Boot 若存在类似 G7615 的 `bootcmd` 自愈逻辑，重启后要用 `printenv` 复核 `bootcmd` 是否还是新值。
- **没有免拆 webFac 流程**：本机型没有验证过免拆刷法，首次刷入用 TTL。
- 通用限制（OpenClash 内核需在线下载、天气需访问 Open-Meteo、UPnP 需先配 WAN 等）见 [根 README](../../README.md) 的「已知限制」。

## 相关文档

- [FLASH-TTL.md](FLASH-TTL.md)：TTL + TFTP 首次刷机、分区环境变量与保护红线（改写自上游 `docs/flashing/ttl-flash-f7615uv3b.md`）
- v4.9 镜像：sysupgrade 33,751,326 bytes，SHA256 `d569dee69e6102449fbb07ca1aeabcb8bb3e1fbd72f749c4e04cfcadce8c690f`；initramfs 30,615,236 bytes，SHA256 `ec5e843882e771d06725e5f1f253d650adde84bad62d266d8ba067d05ae273e2`
- [编译说明](../BUILD.md)：三个型号的完整编译步骤
- [2.5G / NPU offload](../NETWORK-PERFORMANCE.md)：2.5G 吞吐与硬件 offload
- [仓库根 README](../../README.md)：功能、下载与校验值、版本记录、致谢

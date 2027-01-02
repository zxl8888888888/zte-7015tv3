# ZWRT — ZTE F7015TV3 / F7005MV3 / F7615UV3b 定制固件（MYOS-NEW/Vantage + OpenClash + UPnP/PCP）

基于 [fxfall/ZWRT](https://github.com/fxfall/ZWRT)（ImmortalWrt 25.12 / Linux 7.3 / ZX279133）
为 **中兴 ZXHN F7015TV3（电信 10G PON，无 Wi-Fi）**、**ZXHN F7005MV3（中国移动 10G PON，无 Wi-Fi，双 USB）** 和 **ZXHN F7615UV3b（中国联通 FTTR Wi-Fi 6 主网关，MT7916 Wi-Fi 6，双 USB）** 定制的固件。

三个型号共用同一套功能补丁和版本号，分别使用各自的机型配置与 DTS 补丁；从 v4.9 起同步构建、同步发布。仓库已于 2026-12-31 合并原 F7005MV3 仓库并更名为 `zwrt`；F7615UV3b 于同日以同一 v4.9 版本加入。

| 机型 | 机型配置 | 机型文档 |
| :--- | :--- | :--- |
| F7015TV3 | `config/zwrt-f7015tv3-openclash-myos.config` | 本文的 F7015TV3 部分、[FLASH-TTL](docs/FLASH-TTL.md)、[免拆刷机](docs/NO-SERIAL.md)、[排错](docs/TROUBLESHOOTING.md)、[光功率](docs/OPTICAL.md) |
| F7005MV3 | `config/zwrt-f7005mv3-openclash-myos.config` | [docs/f7005mv3/README.md](docs/f7005mv3/README.md)、[免拆刷机](docs/f7005mv3/NO-SERIAL.md)、[TTL 兜底](docs/f7005mv3/FLASH-TTL.md) |
| F7615UV3b | `config/zwrt-f7615uv3b-openclash-myos.config` | [docs/f7615uv3b/README.md](docs/f7615uv3b/README.md)、[TTL 刷机](docs/f7615uv3b/FLASH-TTL.md) |

共用文档：[编译说明](docs/BUILD.md)、[2.5G / NPU offload](docs/NETWORK-PERFORMANCE.md)。

在官方 ZWRT 基础上加入：

- **MYOS-NEW 无 Wi-Fi 主题**（来自 [zxl8888888888/an7581-Mos](https://github.com/zxl8888888888/an7581-Mos) 的 `luci-theme-myos-new`，v1.2.3-**r12**）
  - r12 针对无 Wi-Fi 机型：状态巡检跳过 `network.wireless` / `iwinfo` 采集，标记 `wireless_supported=false`，前端不再显示无线卡片与无线错误
  - 无 Wi-Fi 名单同时包含 `f7015tv3` / `f7005tv3` / `f7015uv3b` / `f7005mv3`
  - **F7615UV3b 带 Wi-Fi（MT7916）**，不在该名单里：主题会检查 `/sys/class/ieee80211`，有无线硬件时按带 Wi-Fi 机型显示 Wi-Fi 卡片和无线状态，不会强制 `wireless_supported=false`
- **Vantage 主题 + Dashboard**（[anothaDev/luci-theme-vantage](https://github.com/anothaDev/luci-theme-vantage) **1.5.1**）：`luci-theme-vantage` + `luci-app-vantage` + 中文语言包；主题列表保留 `Mos` 与 `Vantage`，默认主题仍是 MYOS
- **手动城市天气（v4.9 精确到区县）**：左下角天气不再用 IP 自动定位，也不再调用 Open-Meteo Geocoding 搜索；点击“选择城市”手动搜索内置的中国省/市/区县行政区数据（含港澳台），结果显示并保存到区县级（如 `广东省 · 珠海市 · 香洲区`）；搜索弹窗在桌面和手机上都保持屏幕居中。旧的城市级/自动定位记录会被忽略并提示重新选择，天气数据仍由 Open-Meteo 提供
- **主题列表/选择修复（v4.3，v4.4 完善）**：删除重复的 `MYOS_NEW`，只保留一个 `Mos`；升级时通过保存/恢复脚本保留管理员当前主题，不会被 Design/Bootstrap 默认脚本改回；v4.4 修复 marker 相同时脚本提前退出、主题再次被改回 Design 的问题
- **Vantage 下的 MYOS 首页适配（v4.4，v4.5 完善）**：在 Vantage 点击“首页”时按 MYOS 的完整布局渲染，继续使用 Vantage 的侧栏/顶栏；同时修复标题、Mos 品牌图 404、深色外观跟随，以及无 Wi-Fi 机型隐藏无线卡片。v4.5 把 MYOS 样式限定在首页内容区，不再让按钮/输入框规则污染 Vantage 侧栏和顶栏
- **Mos 登录页与导航修复（v4.6）**：修复登录页卡片卡在左上角的问题；Mos 下隐藏 Vantage 专属的“Dashboard”入口，访问 `/admin` 或 `/admin/dashboard` 时回到 Mos 首页 `/admin/myos`；Vantage 主题下 Dashboard 保持原样
- **2.5G 转发与 NPU 硬件 offload（v4.7）**：保留配置升级的旧设备会自动把 firewall4 的 `flow_offloading` / `flow_offloading_hw` 从旧的 `0/0` 迁移为 `1/1`，让 LAN↔WAN 直连流量进入 ZX279133 NPU，不再全部挤在双核 CPU 软件路径上；MYOS 首页同时显示真实的 NPU 状态。OpenClash 代理流量仍走用户态 Clash，不能用硬件 offload 加速，原因与验证方法见 [2.5G 吞吐与 NPU offload](docs/NETWORK-PERFORMANCE.md)
- **Mos 下拉菜单遮挡修复（v4.8）**：修复“网络 → 防火墙 → 常规设置 → 路由/NAT 卸载 → 流量卸载类型”等下拉菜单被后面的毛玻璃卡片盖住、以及靠近窗口底部时选项超出可视区域的问题；下拉空间改为按当前可视窗口计算，下方不够时自动向上展开，包含打开下拉的卡片临时抬升层级（低于工具栏和侧栏）。没有关闭 OpenClash，也没有改其他网络配置
- **[OpenClash](https://github.com/vernesong/OpenClash) 0.48.002**（替代了之前的 nikki）
- **UPnP IGD + PCP/NAT-PMP**：`miniupnpd-nftables` 2.3.9 + `luci-app-upnp`，首次启动自动启用；LuCI 中文界面
- **升级保护（v4.2）**：拒绝把原始 FIT/initramfs 镜像当 `sysupgrade` 包，避免误刷 `initramfs.itb` 导致 UBI `rootfs` 卷丢失
- **LAN DHCP 默认开启**（上游默认是关闭的，因为板级 `board.json` 为空）
- **F7005MV3 机型支持**：使用独立的 `zte_f7005mv3` 目标配置和 DTS 补丁，支持双 USB（1× USB 3.0 + 1× USB 2.0）；与 F7015TV3 共用其余功能。详见 [docs/f7005mv3/README.md](docs/f7005mv3/README.md)
- **F7615UV3b 机型支持（带 Wi-Fi 6）**：使用独立的 `zte_f7615uv3b` 目标配置和 DTS 补丁，按上游设备定义启用 MT7916 无线（`kmod-mt7915e`、`kmod-mt7916-firmware`、`wpad-openssl`、`zte-wlan-caldata`、`wifi-scripts`、`wireless-regdb`、`iw`、`prplmesh`），支持双 USB、1× 2.5G + 3× 1G。**上游标注测试中，FTTR 下行 mini-OLT 未适配，本仓库仅编译并检查镜像，未实机验证。** 详见 [docs/f7615uv3b/README.md](docs/f7615uv3b/README.md)

> 上游固定到 ZWRT `next` 分支提交 **`770b9f0c`**（2026-12-28）；三个型号使用同一基线。后续版本的三个型号版本号和发布文件保持同步。

## 固件下载

在 [Releases](../../releases) 下载 v4.9 固件；Release 同时提供三个型号：

| 型号 | 正式固件（LuCI / sysupgrade） | 内存版（TFTP/U-Boot 引导） |
| :--- | :--- | :--- |
| F7015TV3 | `zwrt-f7015tv3-openclash-myos-v4.9-sysupgrade.bin` | `zwrt-f7015tv3-openclash-myos-v4.9-initramfs.itb` |
| F7005MV3 | `zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin` | `zwrt-f7005mv3-openclash-myos-v4.9-initramfs.itb` |
| F7615UV3b（Wi-Fi 6） | `zwrt-f7615uv3b-openclash-myos-v4.9-sysupgrade.bin` | `zwrt-f7615uv3b-openclash-myos-v4.9-initramfs.itb` |

校验（release v4.9）：

```text
F7015TV3 sysupgrade.bin  29a2fdb84eba731d0cf27eb83b739fe1f99b68d0bc899f3d3b6d1bdfa51c5e45  (27,248,908 bytes)
F7015TV3 initramfs.itb   6d4d86e549913df2daed537e2a785f6d68b89655d7e59bfc00c619ed833eb57c  (24,773,032 bytes)
F7005MV3 sysupgrade.bin  80fbb519936ddbca7ea6f0c9b684df160709b7d5549b9ae7e215194d19748017  (27,248,923 bytes)
F7005MV3 initramfs.itb   f6cebc67f16c45853b47b18b0264346deaa621625e45921f6256cd0341080497  (24,773,780 bytes)
F7615UV3b sysupgrade.bin  d569dee69e6102449fbb07ca1aeabcb8bb3e1fbd72f749c4e04cfcadce8c690f  (33,751,326 bytes)
F7615UV3b initramfs.itb   ec5e843882e771d06725e5f1f253d650adde84bad62d266d8ba067d05ae273e2  (30,615,236 bytes)
```

> ⚠️ **`initramfs.itb` 绝不能通过 LuCI / `sysupgrade` 刷写**。它只能通过 TFTP/U-Boot 引导到内存。
> v4.1 及更早版本的 `sysupgrade` 会把原始 FIT 当作内核升级包，创建 UBI `kernel` 卷并删除 `rootfs`，
> 造成内核 panic、无限重启。v4.2 起已在升级校验中拒绝原始 FIT/initramfs。
> F7015TV3 恢复步骤见 [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) 第 8 节；F7005MV3 见 [docs/f7005mv3/TROUBLESHOOTING.md](docs/f7005mv3/TROUBLESHOOTING.md) 第 8 节。

后续版本的 Release 会继续同时提供三个型号；文件名中的版本号必须一致。

## 硬件与分区

### F7015TV3

| 项目 | 值 |
| :--- | :--- |
| SoC | ZX279133（双核 A53 + NPU） |
| 内存 / 闪存 | 512 MiB DDR3 / 256 MiB SPI-NAND |
| 网口 | 1× 2.5G（RTL8221B，**就是 lan1**）+ 3× 1G（lan2–lan4） |
| 光口 | GN28L97（XG-PON / 10G-EPON） |
| ZWRT 分区 | `u-boot 3M@0`、`others 2M@0x300000`、`parameter tags 4M@0x500000`、`kernel 16M@0x900000`、`ubi 230M@0x1900000` |

> ⚠️ `parameter tags`（4 MiB @ 0x500000）是出厂 SN/MAC/LOID 与光校准数据，**任何情况下都不要擦写**。

### F7005MV3

| 项目 | 值 |
| :--- | :--- |
| SoC | ZX279133（双核 A53 + NPU） |
| 内存 / 闪存 | 512 MiB DDR3 / 256 MiB SPI-NAND（SkyHigh） |
| 网口 | 1× 2.5G（RTL8221B，**就是 lan1**）+ 3× 1G（lan2–lan4） |
| USB | 1× USB 3.0 + 1× USB 2.0；镜像带 `kmod-usb-storage` / `kmod-usb-storage-uas` / `kmod-usb-ledtrig-usbport` |
| 光口 | GN28L96 / GN28L97 BOSA（XG-PON） |
| ZWRT 分区 | `u-boot 3M@0`、`others 2M@0x300000`、`parameter tags 2M@0x500000`、`kernel 16M@0x700000`、`ubi 233M@0x1700000` |

> ⚠️ `parameter tags`（2 MiB @ 0x500000）是出厂 SN/MAC/LOID 与光校准数据，**任何情况下都不要擦写**。F7005MV3 的旧分区版（`8M + 145M`，已经是 ZWRT 旧布局）不能直接 sysupgrade 到当前 249 MiB 布局，必须先走 TTL 流程，见 [docs/f7005mv3/FLASH-TTL.md](docs/f7005mv3/FLASH-TTL.md)；原厂未刷过的设备可用 D 的免拆流程。

### F7615UV3b（Wi-Fi 6）

| 项目 | 值 |
| :--- | :--- |
| SoC | ZX279133（`133s` 安全启动，双核 A53 + NPU） |
| 内存 / 闪存 | 512 MiB DDR（含 32 MiB Wi-Fi WOE 预留）/ 256 MiB SPI-NAND |
| 无线 | MediaTek MT7916 DBDC **Wi-Fi 6**（`kmod-mt7915e` + `kmod-mt7916-firmware`，开源 `mt76`） |
| 网口 | 1× 2.5G（RTL8221B / RTL8226B 或 ZX279051，自动识别）+ 3× 1G |
| USB | 双 USB |
| 光口 | GN28L97 等多 BOSA 自适应（XG-PON / GPON / XGS-PON / 1G-EPON / 10G-EPON） |
| ZWRT 分区 | `u-boot 3M@0`、`others 2M@0x300000`、`parameter tags 2M@0x500000`、`wlan 2M@0x700000`、`usercfg 8M@0x900000`、`preplugin 6M@0x1100000`、`kernel 16M@0x1700000`、`ubi 216M@0x2700000`、`bbt_reserved 1M@0xff00000` |

> ⚠️ F7615UV3b 前 23 MiB（`mtd0`–`mtd5`，含 `parameter tags`、Wi-Fi 校准所在的 `wlan`、`usercfg`）和尾部 1 MiB `bbt_reserved` 都是只读保护区，**任何情况下都不要擦写**。它的 kernel 起点是 `0x01700000`，**不能套用 F7005MV3 的 `0x00700000` 偏移**。
> 该机型上游标注测试中、FTTR 下行 mini-OLT 未适配，本仓库未实机验证，详见 [docs/f7615uv3b/README.md](docs/f7615uv3b/README.md)。

## 刷机

### A. 已经跑 ZWRT / OpenWrt（三个型号通用，F7615UV3b 需已在大分区布局）

LuCI → 系统 → 备份/固件升级 → 选择对应型号的 `…-v4.9-sysupgrade.bin` → **建议保留配置** → 刷写。
通常 1–2 分钟后重启（备份配置较慢时请多等一会儿），浏览器 `⌘⇧R` 强刷。

> v4.9 会保留 WAN/PPPoE、root 密码、当前主题和 NPU 硬件加速设置；主题迁移脚本会清理重复项并恢复你原来选择的主题。天气旧记录只有城市级，缺少区县字段，升级后左下角会提示重新“选择城市”，手动搜索并选中区县后才显示天气。v4.7 起保留配置升级还会把旧防火墙配置一次性迁移到 `flow_offloading=1` / `flow_offloading_hw=1`，让 NPU 接管直连转发。只有想彻底重置时才取消“保留配置”。
>
> F7005MV3 覆盖安装前请确认设备已是 249 MiB 分区布局（`16 MiB kernel @ 0x700000 + 233 MiB ubi @ 0x1700000`）；已经刷成旧分区版的设备不能直接 sysupgrade，必须先走下方 TTL 兜底流程。原厂未刷过的 F7005MV3 不受此限，可走 D 的免拆流程。
>
> F7615UV3b 覆盖安装前请确认设备已是 `16 MiB kernel @ 0x1700000 + 216 MiB ubi @ 0x2700000` 布局，且安装的是对应 F7615UV3b 的镜像；**不要把它刷到 F7015TV3 / F7005MV3**。

### B. F7015TV3 原厂固件、不想拆机

`docs/NO-SERIAL.md` 有完整步骤与设备侧证据：用 webFac v2 工厂模式拿临时 root telnet →
只读备份 → 写 U-Boot env + 把 **15.5 MB 的 initramfs** 放进空闲 kernel2 槽引导进内存版 →
写 env 指向 kernel → `ubiformat` + `sysupgrade -n`。全程不需要 TTL、不需要拆机。

> ⚠️ 关键：`kinit` 槽只有 16 MB，**必须用 15.5 MB 内存版**（`i2.itb` 这类），
> 不能把 24 MB 的 v4 initramfs 塞进去，否则会因截断进入重启循环（需要 TTL 救砖）。

### C. F7015TV3 原厂固件 + TTL 串口

完整步骤见 [docs/FLASH-TTL.md](docs/FLASH-TTL.md)。

### D. F7005MV3 原厂固件（免拆刷机；TTL 仅作兜底）

**已实机验证**：原厂 F7005MV3（中国移动，`V2.3.0P1T11` / U-Boot `V2.0.0P1N19`）。完整步骤、备份命令、bootweb 与 U-Boot env 写法、回收红线见 [docs/f7005mv3/NO-SERIAL.md](docs/f7005mv3/NO-SERIAL.md)。

流程概要：

1. 原厂 Web 用 `CMCCAdmin` + 超级管理员密码登录，核对型号、SN、软件/BOOT 版本。
2. 用 `zteOnu` 打开临时 telnet。**中国移动版 webFac 在 80 端口**（8080 端口实测只返回 `no_cmd_match`）：
   `./zteonu -i 192.168.1.1 --port 80 --iface <直连网卡> -u CMCCAdmin -p '<超级密码>'`
   临时账号会过期，失效就重跑；不需要重启设备。
3. 通过临时 telnet root **先备份**：`mtd1`–`mtd11` 是完整 256 MiB Flash，建议连 `mtd12`/`mtd13` 一起备份到以 SN 命名的新文件夹，并核对 MD5/SHA256。原厂 `/tmp` 只有 15 MB，临时镜像请放 `/upgtempfile`（100 MB）。
4. 把 v4.9 的 `initramfs.itb` 填充到 `0x17c0000` 后写入空闲的原厂 kernel 槽（实测从 rootfs1 启动时为 kernel2 / mtd8 @0；从 rootfs2 启动时改用 kernel1 并相应修改 bootcmd 地址）。可同时把 bootweb 写到原厂 `others` 尾部 `0x4C0000`。
5. 在原厂 U-Boot env（u-boot 分区偏移 `0x280000`、128 KiB）上修改 `bootcmd`、`bootweb`、`initrd_high` 和 `mtdparts`，重算 CRC32 后写回并回读校验。完整 `bootcmd`、`mtdparts` 和 CRC 说明见详细文档。
6. 重启进入内存版 ZWRT，上传并校验 v4.9 `…-sysupgrade.bin`，执行 `ubidetach -m 4; ubiformat /dev/mtd4 -y; sysupgrade -n /tmp/…-sysupgrade.bin`。
7. 重启进入正式 ZWRT；尽快设置 root 密码。

> ⚠️ 免拆流程会改 U-Boot 环境变量和原厂分区，**先备份、准备 TTL 兜底**。若原厂版本的 webFac 被封堵，或设备已经处于旧 `8M + 145M` 布局，使用 [docs/f7005mv3/FLASH-TTL.md](docs/f7005mv3/FLASH-TTL.md) 的 TTL 流程。
> bootweb 必须在原厂阶段写入 `others` 尾部；刷成 ZWRT 后内核 DTS 会把 `others` 标为只读，不能再从 Linux 写标准 bootweb 槽。已经刷成 ZWRT 后才补装 bootweb 的变通做法见详细文档附录。

> bootweb 安装后：电脑网卡设为 `192.168.9.2/24`，光猫上电时按住 Reset 约 3~4 秒，访问 `http://192.168.9.1`，上传 `…-v4.9-sysupgrade.bin` 即可网页恢复。需要实际按键，详见详细文档。

> ⚠️ **已经是旧分区版（`8M + 145M @ 0x6700000`）的 ZWRT 设备必读**：此前刷过旧版小分区的机器，**严禁在旧系统内直接执行 `sysupgrade` 升级到当前 249 MiB 大分区版本**！必须重新接入 TTL 进入 U-Boot，先通过 `initramfs.itb` 刷入新版固件，再在升级重启时进入 U-Boot 更新并保存 249 MiB 分区环境变量。

### E. F7615UV3b 原厂固件（TTL + TFTP，测试中 / 未实机验证）

F7615UV3b 首次刷入同样需要 TTL + TFTP：先备份只读分区，再 TFTP 引导 `…-initramfs.itb` 进入内存版，在内存版中 `ubiformat /dev/mtd7` 并 `sysupgrade -n` 正式包，最后在重启时打断进入 U-Boot 设置并保存 `mtdparts` / `bootcmd`。完整步骤、分区偏移、`0x1700000` kernel 起点和 `bbt_reserved` 保护见 [docs/f7615uv3b/FLASH-TTL.md](docs/f7615uv3b/FLASH-TTL.md)。

> ⚠️ 该机型上游标注**测试中**，FTTR 下行 mini-OLT 未适配，本仓库只编译并检查了镜像、**没有实机验证**；刷机前请确认机型是 F7615UV3b，**绝不能用 F7005MV3 的 `0x00700000` 偏移或 F7615 镜像刷其他型号**。

## 版本记录

- **v4.9**（2026-12-30；F7005MV3 于 2026-12-31 同步加入）
  - **文档更新（2027-01-02）**：新增 F7005MV3 原厂免拆刷机说明 [docs/f7005mv3/NO-SERIAL.md](docs/f7005mv3/NO-SERIAL.md)（webFac 80 端口 → 临时 telnet → 全分区备份 → bootweb/initramfs/U-Boot env → 内存版 sysupgrade），已在中国移动原厂 `V2.3.0P1T11` / U-Boot `V2.0.0P1N19` 上实机走通。本次只更新文档，固件仍为 v4.9。
  - **F7615UV3b 首次加入（2026-12-31，同一 v4.9）**：带 Wi-Fi 6 的第三套机型支持。使用 `zte_f7615uv3b` 配置、`0001-f7615uv3b-u-boot-writable.patch`，并按上游设备定义启用 MT7916 无线（`kmod-mt7915e`、`kmod-mt7916-firmware`、`wpad-openssl`、`zte-wlan-caldata`、`wifi-scripts`、`wireless-regdb`、`iw`、`prplmesh` + helper）。它不在 no-wireless 名单里，MYOS 主题会按带 Wi-Fi 机型显示无线卡片。**上游标注测试中、FTTR 下行口未适配，本仓库只编译并检查镜像，未实机验证。** 详见 [docs/f7615uv3b/README.md](docs/f7615uv3b/README.md)
  - **F7005MV3 首次发布**：与 F7015TV3 同版本 v4.9，完整同步全部功能；机型适配使用 `zte_f7005mv3` 配置、F7005MV3 DTS 的 u-boot 可写补丁和无 Wi-Fi 名单。原 `zte-7005mv3` 仓库已合并进本仓库，详见 [docs/f7005mv3/README.md](docs/f7005mv3/README.md)
  - 天气城市改为纯手动选择，不再使用 IP 自动定位和在线城市搜索：加入内置中国行政区数据，按省/市/区县三级匹配并直接使用区县坐标查询天气，例如 `广东省 · 珠海市 · 香洲区`
  - 旧的市级/自动定位 `luci.main.weather_*` 没有 `weather_district` 字段，会被忽略；升级后左下角显示“未选择城市”，点击“选择城市”手动搜索并选中区县即可。之后天气卡片按省/市/区县显示并自动换行
  - 搜索弹窗显式使用 `position:fixed; inset:0; margin:auto`，桌面与手机视口都保持居中；支持中文城市/区县名和带省市区一起输入，最多返回 40 条并提示匹配总数
  - 天气数据仍由 Open-Meteo 提供；城市/区县搜索改用内置的中国行政区数据（含港澳台），不再依赖 `geocoding-api.open-meteo.com`，海外城市搜索不再提供。数据来源与 MIT 许可见 `weather/README.md`
  - 保留 v4.8 的下拉菜单遮挡修复、v4.7 的 NPU 硬件 offload 自动迁移等
- **v4.8**（2026-12-30）
  - 修复 Mos 主题下“流量卸载类型”等下拉菜单被遮挡：`.cbi-section` 的 `backdrop-filter` 毛玻璃会创建 stacking context，打开的下拉菜单即使 `z-index` 很高也被困在卡片内部，后面的“区域”卡片会盖住选项
  - 修复下拉菜单在浏览器窗口底部附近不自动向上翻转的问题：LuCI `ui.js` 原本只按滚动容器的整页高度计算可用空间，现在改用容器与可视窗口的交集，下方空间不足时向上展开，最大高度也限制在可见范围内
  - Mos 新增 `.cbi-section:has(.cbi-dropdown[open])` 规则，临时把包含打开下拉的卡片抬到 `z-index:50`，高于后续卡片但低于工具栏（60）、侧栏（100）和弹窗（1000）；同步更新 `refine.css` 缓存版本
  - 保留 v4.7 的 NPU 硬件 offload 自动迁移、MYOS 加速状态显示，以及 OpenClash、UPnP、主题等原有功能
- **v4.7**（2026-12-30）
  - 修复 2.5G 网口协商 2500 Mbps、直连测速却约 800 Mbps 的根因：保留配置升级的设备沿用了旧 `/etc/config/firewall` 的 `flow_offloading=0` / `flow_offloading_hw=0`，NPU 和 flowtable 一直未启用，所有转发走双核 CPU。新增首次启动迁移脚本，把两项设为 `1`；迁移标记保存在 `luci.main`，之后手动关闭硬件加速不会被升级覆盖
  - MYOS 首页“硬件加速”状态改为读取防火墙开关与 `/proc/net/nf_flowtable_summary`，显示 NPU 硬件加速、待机、未接管或未启用，不再因为设备没有 `luci.turboacc` 而一直显示“未获取”
  - OpenClash 的国内放行/本地流量可继续进入 NPU；命中代理规则的流量会重定向到用户态 Clash `:7892`，不在 flowtable 路径里，不能由 NPU 加速。排查与验证见 `docs/NETWORK-PERFORMANCE.md`
  - 保留 v4.6 的 Mos 登录页与导航修复、Vantage 首页适配、主题升级保留、手动天气、OpenClash、UPnP 与 raw FIT 升级保护
- **v4.6**（2026-12-29）
  - Mos 登录页修复：`.m-auth` 是 `<body>` 自身的类，v4.5 的样式作用域把它误写成后代选择器；现在 `body.myos-new.m-auth` 重新成为居中网格，登录卡片恢复正常位置
  - Mos 导航修复：在 MYOS 的侧栏构建中过滤 Vantage 专属的 `admin/dashboard` 入口；登录后以及直接访问 `/admin`、`/admin/dashboard` 时由 MYOS 模板跳转到 `/admin/myos`
  - 保留 Vantage 主题的 Dashboard 入口和 Vantage 默认落地行为；不依赖 LuCI 会缓存的菜单 `depends.uci` 做主题判断
  - 保留 v4.5 的首页样式隔离、Vantage 首页适配、主题升级保留、手动天气、OpenClash、UPnP 与升级保护
- **v4.5**（2026-12-29）
  - 修复 Vantage 下首页侧栏/顶栏被 MYOS 样式污染：MYOS 的全局 `button`、`a`、表单和标题样式只作用于 `.myos-new` 内容范围，Vantage 外壳恢复自身样式
  - `myos-new` 标识从 `<body>` 移到首页 `<main id="maincontent">`；MYOS 主题仍以 `<body class="myos-new">` 为根，行为不变
  - 首页端口详情、卡片选择器和拖拽提示挂载到内容区，继续使用 MYOS 的弹窗和控件样式
  - 更新 MYOS/Vantage 的样式与 `layout.js` 缓存版本；保留 v4.4 的首页适配、主题保留、手动天气、OpenClash、UPnP 与升级保护
- **v4.4**（2026-12-29）
  - Vantage 下“首页”适配：`/admin/myos` 在 Vantage 外壳中条件加载 MYOS 的 CSS 与 `layout.js`，解决图标巨型化、页面高达约 29000 像素的问题；标题恢复为“首页”，品牌图改用 MYOS 资源（修复 404），深浅外观跟随 Vantage，无 Wi-Fi 机型隐藏无线卡片
  - 修复主题选择迁移：`99-zz-myos-theme` 不再因 marker 相同而提前退出，保留配置升级在每次新 rootfs 都恢复原主题；只恢复 `Mos`/`Vantage`，防回退到 `design`
  - 首页设备信息区分“Mos 主题”与当前 Vantage 主题，主题更新按钮文案标明 Mos
  - 保留 v4.3 的手动城市天气、OpenClash、UPnP IGD + PCP/NAT-PMP、oaf.db 与 raw FIT 升级保护
- **v4.3**（2026-12-29）
  - 主题列表修复：去掉重复的 `MYOS_NEW`，只保留一个 `Mos`，并加入 `Vantage`；默认主题仍为 MYOS
  - 升级保留当前主题：新增 `20-zz-myos-theme-save` + `99-zz-myos-theme` 恢复逻辑，避免 Design/Bootstrap 的默认脚本在每次新 rootfs 上把主题改回 design
  - 手动城市天气：移除 IP 自动定位；左下角天气卡片支持搜索/选择城市，城市保存到 `luci.main.weather_*`，30 分钟缓存
  - 加入 `anothaDev/luci-theme-vantage` 1.5.1（主题 + Dashboard + zh-cn）；`luci-app-vantage` 让 `/admin/dashboard` 显示 Vantage 实时面板，无 Wi-Fi 设备按 wired-only 降级
  - 保留 v4.2 的 raw FIT 升级保护、UPnP IGD + PCP/NAT-PMP、oaf.db、OpenClash 等
- **v4.2**（2026-12-28）
  - 修复误刷 `initramfs.itb` 导致 UBI `rootfs` 丢失的变砖路径：`platform_check_image` / `platform_do_upgrade` 拒绝原始 FIT/initramfs，必须使用含 kernel+rootfs 的 sysupgrade tar
  - 新增 **UPnP IGD + PCP/NAT-PMP**：`miniupnpd-nftables` 2.3.9 + `luci-app-upnp` + `zh-cn`，首次启动脚本自动启用；`enable_natpmp=1` 会同时打开 PCP/NAT-PMP（`enable_pcp_pmp=yes`）
  - 保留 v4.1 的主题修复、内置 oaf.db、OpenClash 等
- **v4.1**（2026-12-28）
  - 主题 `model_has_wireless` 补丁：F7015TV3/F7005TV3/F7015UV3b 等无 Wi-Fi 型号不再采集
    `network.wireless` / `iwinfo`，并加 `/sys/class/ieee80211` 兜底，消除「部分采集源暂不可用」无线错误
  - 内置 **oaf.db**（ZOAF v2，来自 [m-os-behavior-management](https://github.com/zxl8888888888/m-os-behavior-management)：
    **887 应用 / 1466 域名**），放到 `/etc/sqm-npu/oaf.db`，ZTE 智能 SQM 开箱即用应用识别
- **v4.0**（2026-12-28）
  - 上游 ZWRT 同步到 `770b9f0c`
  - 主题换成 [an7581-Mos](https://github.com/zxl8888888888/an7581-Mos) 的 **r12 无 Wi-Fi 版**
  - **删除 nikki**（连同 mihomo / yq 预编译包），换成 **OpenClash 0.48.002**（依赖 ruby 3.4.13、dnsmasq-full、bash、curl、unzip）
  - 关闭 ruby YJIT（`*_ENABLE_YJIT`），避免拉入 rust/host 长编译
  - 清理上游已删除的旧补丁文件（dropbear 0001–0008、zlib 002–005）
- **v3.0**（2026-12-16）：UI 换成 an7581-an7583 的 `luci-theme-myos-new 1.2.3-r11`
- **v2.0**：修复主题默认值被 `99-zx279133-theme` 覆盖的问题（新增 `99-zz-myos-theme`），LAN DHCP 默认开启
- **v1.0**：首次加入 MYOS-NEW 主题 + nikki

## 本仓库相对上游的改动

| 改动 | 位置 |
| :--- | :--- |
| u-boot 分区改为可写（否则内存版里改不了 U-Boot env） | `patches/0001-f7015tv3-u-boot-writable.patch`、`patches/0001-f7005mv3-u-boot-writable.patch`、`patches/0001-f7615uv3b-u-boot-writable.patch` |
| 首次启动自动开启 LAN DHCPv4 | `patches/uci-defaults/99-zte-onu-dhcp` |
| 主题 `model_has_wireless`：无 Wi-Fi 型号跳过 wireless/iwinfo（含 `f7005mv3`） | `patches/0002-myos-no-wireless.patch` |
| 拒绝原始 FIT/initramfs 升级包（v4.2 防误刷） | `patches/0003-zte-reject-raw-fit-sysupgrade.patch` |
| F7005MV3 机型支持（`zte_f7005mv3` 配置、DTS、无 Wi-Fi 名单） | `config/zwrt-f7005mv3-openclash-myos.config`、`patches/0001-f7005mv3-u-boot-writable.patch`、`patches/0002-myos-no-wireless.patch` |
| F7615UV3b 机型支持（`zte_f7615uv3b` 配置、DTS、带 MT7916 Wi-Fi 6，不加入 no-wireless 名单） | `config/zwrt-f7615uv3b-openclash-myos.config`、`patches/0001-f7615uv3b-u-boot-writable.patch` |
| 手动天气城市（v4.3 移除 IP 自动定位；v4.9 改用内置行政区数据并精确到区县） | `patches/0004-myos-weather-manual-city.patch`、`patches/0016-myos-weather-district.patch`、`weather/` |
| 主题列表只保留 Mos + Vantage；升级时始终恢复管理员当前主题（v4.4 修复 marker 提前退出） | `patches/0005-myos-theme-list-vantage.patch`、`patches/uci-defaults/20-zz-myos-theme-save`、`patches/uci-defaults/99-zz-myos-theme` |
| Vantage 主题注册但不强制切换默认主题 | `patches/0006-vantage-register-without-default.patch` |
| Vantage 下的 MYOS 首页兼容（CSS、布局脚本、外观跟随；`myos-new` 作用域放在 `main`） | `patches/0007-vantage-myoshome-compat.patch` |
| MYOS 首页细节：标题/品牌资源、非 Wi-Fi 隐藏无线卡片、主题文案 | `patches/0008-myos-home-compat-details.patch` |
| MYOS 样式隔离到内容区、弹窗挂载到内容区、缓存版本更新 | `patches/0009-myos-content-scope.patch` |
| Mos 登录页居中修复（`.m-auth` 作用域） | `patches/0010-myos-login-auth-scope.patch` |
| Mos 侧栏隐藏 Vantage Dashboard 入口 | `patches/0011-myos-hide-vantage-dashboard-menu.patch` |
| Mos 下 `/admin` 与 `/admin/dashboard` 跳转回 `/admin/myos` | `patches/0012-myos-dashboard-route.patch` |
| MYOS 首页读取 ZTE NPU/flowtable 状态 | `patches/0013-myos-zte-acceleration-status.patch` |
| 旧配置升级时开启 NPU flow offload | `patches/uci-defaults/99-zz-zte-flow-offload` |
| LuCI 下拉菜单按可视窗口定位并自动向上展开 | `patches/0014-luci-dropdown-viewport-fit.patch` |
| Mos 卡片内下拉抬升层级，避免被后续卡片遮挡 | `patches/0015-myos-dropdown-layer.patch` |
| 天气手动搜索省/市/区县（本地数据），弹窗居中 | `patches/0016-myos-weather-district.patch`、`weather/china_admin_divisions.json` |
| 首次启动启用 UPnP IGD + PCP/NAT-PMP | `patches/uci-defaults/99-zz-upnp-pcp` |
| ZTE SQM 应用特征库 `oaf.db`（887 应用 / 1466 域名，ZOAF v2） | `oaf/oaf.db`（源 `oaf/signatures.src`，转换 `tools/convert_oaf.py`） |
| 加入 `luci-theme-myos-new`（r12 无 Wi-Fi 版，来自 an7581-Mos） | 见 `docs/BUILD.md` |
| 加入 Vantage 主题 + Dashboard（1.5.1，来自 anothaDev/luci-theme-vantage） | 见 `docs/BUILD.md` |
| 加入 `luci-app-openclash`（0.48.002，来自 vernesong/OpenClash） | 见 `docs/BUILD.md` |
| 关闭 `RUBY_ENABLE_YJIT` | 三份 `config/zwrt-*.config` |
| 完整 `.config`（含所有开关） | `config/zwrt-f7015tv3-openclash-myos.config`、`config/zwrt-f7005mv3-openclash-myos.config`、`config/zwrt-f7615uv3b-openclash-myos.config` |
| 自制工具：静态 MTD 擦写/校验器、同端口 TFTP 接收器、串口代理 | `tools/` |

## 已知限制

- **电话口（POTS）**：F7015TV3 的 POTS 没有驱动，源码 DTS 明确写着 `POTS is not supported by the open-source driver stack`；F7005MV3 没有 Wi-Fi、没有电话口。
- **普通 U-Boot 的网页控制台不支持 ZX279133**；F7005MV3 可在原厂阶段把社区 bootweb 写入 `others` 尾部（U-Boot standalone uImage），用于网页救砖，步骤见 [F7005MV3 免拆说明](docs/f7005mv3/NO-SERIAL.md)。上电按住 Reset 进入恢复页面需要物理按键，尚未在本仓库做实际页面刷写验证。
- **initramfs 不能当作 sysupgrade 包，也不能放进最终的 16 MiB kernel 分区**（v4.9 约 24 MB，F7615UV3b 约 29 MB）。TTL 流程用 TFTP 引导进内存；F7005MV3 免拆流程会临时占用原厂空闲的 40 MiB kernel1/kernel2 槽，再由 U-Boot 的 `nand read` / `bootm` 引导，正式 sysupgrade 会回收该区域。
- **UPnP IGD / PCP/NAT-PMP 需要先配置 WAN 接口**；`miniupnpd` 会从 ubus 自动发现 WAN，也可在 LuCI 的 UPnP 页面手动指定外部接口。
- **Vantage Dashboard 在 Vantage 主题下占用 `/admin/dashboard`**；Mos 主题下侧栏不显示该 Vantage 入口，`/admin`、`/admin/dashboard` 会跳回 `/admin/myos`（MYOS 首页在 Vantage 下仍用 Vantage 外壳渲染，v4.5 起 MYOS 样式只作用于首页内容区）；无 Wi-Fi 设备上 `luci.vantage wireless` 返回空对象，面板按 wired-only 显示。
- **天气城市需要手动选择**，且路由器需能访问 Open-Meteo；左下角未选择城市时会显示“选择城市”。城市设置保存在 `luci.main.weather_*`。
- **F7015TV3 光功率读数偏低时先查物理光纤链路**：[docs/OPTICAL.md](docs/OPTICAL.md) 记录了同平台 RX -26.38 dBm、原厂补偿关闭的排查证据；`pon.main.ddm_*_offset` 只改变显示，不改善接收光功率。F7005MV3 的光功率以设备实际读数与型号文档为准。
- **OpenClash 内核需自行下载**：`luci-app-openclash` 只带界面与脚本（约 3 MB），首次使用要在 OpenClash 设置里在线下载 Clash 内核，或手动放到 `/etc/openclash/core/`。
- 三个型号的原厂系统分区都会被新的 UBI 布局覆盖，**回退原厂需要对应型号的完整固件/完整闪存备份**。已经刷成旧 `8M + 145M` 布局的 F7005MV3 不能直接 sysupgrade 到 249 MiB 布局，必须先按 [docs/f7005mv3/FLASH-TTL.md](docs/f7005mv3/FLASH-TTL.md) 操作。
- **F7005MV3 原厂免拆流程依赖 webFac 临时 telnet**（中国移动版实测在 80 端口）；如果原厂版本封堵了工厂模式，需要改走 TTL。该流程已在中国移动原厂 `V2.3.0P1T11` 上验证，其他原厂版本请先核对版本和分区表。
- **F7615UV3b 上游标注测试中、未实机验证**：本仓库只编译并检查了镜像内容。FTTR 下行 mini-OLT 未适配；MT7916 Wi-Fi、U-Boot 环境变量是否会被自愈重置都需要实机确认。详见 [docs/f7615uv3b/README.md](docs/f7615uv3b/README.md)。
- 主题的 Lua 控制器里有个 `opkg status` 调用，而本系统用 apk 包管理，只影响主题里一处状态显示。

## 备份与回退

刷机前请务必先备份全部只读/校准分区：F7015TV3 的备份方法见 `docs/NO-SERIAL.md` 的「备份」一节；F7005MV3 见 [docs/f7005mv3/NO-SERIAL.md](docs/f7005mv3/NO-SERIAL.md)（原厂免拆流程的备份步骤）或 [docs/f7005mv3/FLASH-TTL.md](docs/f7005mv3/FLASH-TTL.md)（TTL 流程）；F7615UV3b 见 [docs/f7615uv3b/FLASH-TTL.md](docs/f7615uv3b/FLASH-TTL.md)（需备份 `mtd0`–`mtd5` 和 `mtd8`，其中 `wlan` 分区保存 MT7916 Wi-Fi 校准）。
备份文件包含设备的 MAC/SN/密钥，**不要提交到公开仓库**。

## 免责

刷机有变砖风险，操作前请确认你能接受最坏结果（重刷厂商固件 / 编程器救砖）。
本仓库内容仅用于自有设备的研究与维护。

## 致谢

- [fxfall/ZWRT](https://github.com/fxfall/ZWRT) — ZX279133 的 ImmortalWrt 适配（含 F7005MV3、F7615UV3b 设备定义与 Wi-Fi 支持）
- [zxl8888888888/an7581-Mos](https://github.com/zxl8888888888/an7581-Mos) — MYOS-NEW（Mos）无 Wi-Fi 主题
- [anothaDev/luci-theme-vantage](https://github.com/anothaDev/luci-theme-vantage) — Vantage 主题与 Dashboard
- [vernesong/OpenClash](https://github.com/vernesong/OpenClash) — OpenClash
- [Septrum101/zteOnu](https://github.com/Septrum101/zteOnu) — webFac 工厂模式工具
- [jn7163/ZWRT-F7005MV3](https://github.com/jn7163/ZWRT-F7005MV3) — F7005MV3 免拆备份/刷机工具包与 bootweb（本文使用的 `bootweb-f7005.img`、`mtd_flash_aarch64` 来源）
- [Nattsu39/zte133-flash](https://github.com/Nattsu39/zte133-flash) — F7005MV3 bootweb、5 分区布局与免拆方案参考
- [qiudz/zte-f7015tv3-telnet-solidify](https://github.com/qiudz/zte-f7015tv3-telnet-solidify) — F7015TV3 webFac 协议分析
- 原 `zte-7005mv3` 仓库的 F7005MV3 v4.9 机型适配（已合并进本仓库）

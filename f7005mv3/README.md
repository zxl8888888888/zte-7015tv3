# ZTE F7005MV3 — ZWRT 定制固件（MYOS-NEW/Vantage 主题 + OpenClash + UPnP/PCP）v4.9

基于 [fxfall/ZWRT](https://github.com/fxfall/ZWRT)（ImmortalWrt 25.12 / Linux 7.3 / ZX279133，固定提交 `770b9f0c`）
为 **中兴 ZXHN F7005MV3（中国移动 10G PON 光猫，无 Wi-Fi，双 USB）** 定制的固件。

功能完整移植自 [zxl8888888888/zte-7015tv3](https://github.com/zxl8888888888/zte-7015tv3)（v4.9），
并针对 F7005MV3（`zte_f7005mv3`）做了机型适配。

在官方 ZWRT 基础上加入：

- **MYOS-NEW 无 Wi-Fi 主题**（来自 [zxl8888888888/an7581-Mos](https://github.com/zxl8888888888/an7581-Mos) 的 `luci-theme-myos-new`，v1.2.3-**r12**，固定标签 `fw-20261227-095604-37`）
  - r12 针对无 Wi-Fi 机型：状态巡检跳过 `network.wireless` / `iwinfo` 采集，标记 `wireless_supported=false`，前端不再显示无线卡片与无线错误
  - `model_has_wireless` 机型名单加入 `f7005mv3`（同时保留 `/sys/class/ieee80211` 兜底）
- **Vantage 主题 + Dashboard**（[anothaDev/luci-theme-vantage](https://github.com/anothaDev/luci-theme-vantage) **1.5.1**）：`luci-theme-vantage` + `luci-app-vantage` + 中文语言包；主题列表保留 `Mos` 与 `Vantage`，默认主题仍是 MYOS
- **手动城市天气（精确到区县）**：左下角天气不再用 IP 自动定位，也不再调用 Open-Meteo Geocoding 搜索；点击“选择城市”手动搜索内置的中国省/市/区县行政区数据（含港澳台），结果显示并保存到区县级（如 `广东省 · 珠海市 · 香洲区`）；搜索弹窗在桌面和手机上都保持屏幕居中。旧的城市级/自动定位记录会被忽略并提示重新选择，天气数据仍由 Open-Meteo 提供
- **主题列表/选择修复**：删除重复的 `MYOS_NEW`，只保留一个 `Mos`；升级时通过保存/恢复脚本保留管理员当前主题，不会被 Design/Bootstrap 默认脚本改回
- **Vantage 下的 MYOS 首页适配**：在 Vantage 点击“首页”时按 MYOS 的完整布局渲染，继续使用 Vantage 的侧栏/顶栏；同时修复标题、Mos 品牌图 404、深色外观跟随，以及无 Wi-Fi 机型隐藏无线卡片。MYOS 样式限定在首页内容区，不再污染 Vantage 侧栏和顶栏
- **Mos 登录页与导航修复**：修复登录页卡片卡在左上角的问题；Mos 下隐藏 Vantage 专属的“Dashboard”入口，访问 `/admin` 或 `/admin/dashboard` 时回到 Mos 首页 `/admin/myos`；Vantage 主题下 Dashboard 保持原样
- **2.5G 转发与 NPU 硬件 offload**：保留配置升级的旧设备会自动把 firewall4 的 `flow_offloading` / `flow_offloading_hw` 从旧的 `0/0` 迁移为 `1/1`，让 LAN↔WAN 直连流量进入 ZX279133 NPU，不再全部挤在双核 CPU 软件路径上；MYOS 首页同时显示真实的 NPU 状态。原因与验证方法见 [2.5G 吞吐与 NPU offload](docs/NETWORK-PERFORMANCE.md)
- **Mos 下拉菜单遮挡修复**：修复“网络 → 防火墙 → 常规设置 → 路由/NAT 卸载 → 流量卸载类型”等下拉菜单被后面的毛玻璃卡片盖住、以及靠近窗口底部时选项超出可视区域的问题；下拉空间改为按当前可视窗口计算，下方不够时自动向上展开，包含打开下拉的卡片临时抬升层级
- **[OpenClash](https://github.com/vernesong/OpenClash) 0.48.002**：自带界面与脚本
- **UPnP IGD + PCP/NAT-PMP**：`miniupnpd-nftables` 2.3.9 + `luci-app-upnp`，首次启动自动启用；LuCI 中文界面
- **升级保护**：拒绝把原始 FIT/initramfs 镜像当 `sysupgrade` 包，避免误刷 `initramfs.itb` 导致 UBI `rootfs` 卷丢失
- **LAN DHCP 默认开启**（上游默认是关闭的，因为板级 `board.json` 为空）
- **u-boot 分区可写**：与 7015tv3 固件一致，DTS 去掉 u-boot 分区的 `read-only`，便于在内存版中更新 U-Boot 环境变量（⚠️ 普通用户请勿擦写 `u-boot` / `others` / `parameter tags`）
- **双 USB 可用**：F7005MV3 板载 1× USB 3.0 + 1× USB 2.0；ZX279133 的 xHCI 驱动内置于内核，镜像已带 `kmod-usb-storage` / `kmod-usb-storage-uas` / `kmod-usb-ledtrig-usbport`

## 固件下载

在 [Releases](../releases) 下载 v4.9 固件（标签 `v4.9`，版本号与 [zte-7015tv3](https://github.com/zxl8888888888/zte-7015tv3) 同步）。

| 文件 | 用途 |
| :--- | :--- |
| `zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin` | **正式固件**，LuCI / 系统升级用这个 |
| `zwrt-f7005mv3-openclash-myos-v4.9-initramfs.itb` | 内存版，仅用于 TFTP 引导/救砖（**不能写入 16 MB kernel 槽，也不能当 sysupgrade 包**） |

校验（release `v4.9`）：

```
sysupgrade.bin  80fbb519936ddbca7ea6f0c9b684df160709b7d5549b9ae7e215194d19748017  (27,248,923 bytes)
initramfs.itb   f6cebc67f16c45853b47b18b0264346deaa621625e45921f6256cd0341080497  (24,773,780 bytes)
```

> ⚠️ **`initramfs.itb` 绝不能通过 LuCI / `sysupgrade` 刷写**。它只能通过 TFTP/U-Boot 引导到内存。
> 本固件会在升级校验阶段拒绝原始 FIT/initramfs（`patches/0003-zte-reject-raw-fit-sysupgrade.patch`）。

## 硬件与分区

| 项目 | 值 |
| :--- | :--- |
| SoC | ZX279133（双核 A53 + NPU） |
| 内存 / 闪存 | 512 MiB DDR3 / 256 MiB SPI-NAND（SkyHigh） |
| 网口 | 1× 2.5G（RTL8221B，**就是 lan1**）+ 3× 1G（lan2–lan4） |
| USB | 1× USB 3.0 + 1× USB 2.0 |
| 光口 | GN28L96 / GN28L97 BOSA（XG-PON） |
| ZWRT 分区 | `u-boot 3M@0`、`others 2M@0x300000`、`parameter tags 2M@0x500000`、`kernel 16M@0x700000`、`ubi 233M@0x1700000` |

> ⚠️ `parameter tags`（2 MiB @ 0x500000）是出厂 SN/MAC/LOID 与光校准数据（`bob_GN28L96_gpon.bin` 等），**任何情况下都不要擦写**。

## 刷机

### A. 已经跑 ZWRT / 本固件（最简单）

LuCI → 系统 → 备份/固件升级 → 选 `zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin` → **建议保留配置** → 刷写。
通常 1–2 分钟后重启（备份配置较慢时请多等一会儿），浏览器 `⌘⇧R` 强刷。

> 覆盖安装时，请确认设备已是 ZWRT 的 249 MiB 分区布局（`16 MiB kernel @ 0x700000 + 233 MiB ubi @ 0x1700000`）。

### B. 原厂固件（TTL + TFTP）

原厂固件首次刷入需要 TTL 打断 U-Boot、TFTP 引导内存版、再刷持久化包并修改保存 249 MiB 分区环境变量，完整步骤见 [docs/FLASH-TTL.md](docs/FLASH-TTL.md)（同步自 ZWRT `docs/flashing/ttl-flash-f7005mv3.md`）。

> ⚠️ **旧分区版（`8M + 145M @ 0x6700000`）用户必读**：此前刷过旧版小分区的机器，**严禁在旧系统内直接执行 `sysupgrade` 升级到当前 249 MiB 大分区版本**！必须重新接入 TTL 进入 U-Boot，先通过 `initramfs.itb` 刷入新版固件，再在升级重启时进入 U-Boot 更新并保存 249 MiB 分区环境变量。

## 版本记录

- **v4.9**（2026-12-31）
  - 首次发布 **F7005MV3** 固件（标签 `v4.9`），完整复刻 `zte-7015tv3` v4.9 的全部功能，版本号与 7015tv3 保持一致（以后编译直接跟随 7015tv3 版本号）：
    MYOS-NEW 无 Wi-Fi 主题（r12）+ Vantage 主题/Dashboard、手动城市天气（区县级，本地行政区数据）、主题列表与升级保留修复、Vantage 下 MYOS 首页适配、Mos 登录页/导航修复、下拉菜单遮挡修复、OpenClash 0.48.002、UPnP IGD + PCP/NAT-PMP 默认启用、NPU 硬件 offload 首次启动迁移、拒绝原始 FIT 升级包、内置 `oaf.db`（887 应用 / 1466 域名）、LAN DHCP 默认开启
  - 机型适配：目标配置切到 `zte_f7005mv3`；`model_has_wireless` 加入 `f7005mv3`；F7005MV3 DTS 的 `u-boot` 分区改为可写（与 7015tv3 一致）
  - 版本标识与 7015tv3 v4.9 一致：固件内部保持上游默认 `ZWRT 25.12-SNAPSHOT 1`（不注入额外版本号），发布标签与文件名使用 `v4.9`
  - 继承 7015tv3 v4.9 的天气区县搜索、v4.8 下拉菜单修复、v4.7 NPU offload 迁移、v4.2 raw FIT 升级保护等全部改动

## 本仓库相对上游的改动

| 改动 | 位置 |
| :--- | :--- |
| u-boot 分区改为可写（便于内存版更新 U-Boot env） | `patches/0001-f7005mv3-u-boot-writable.patch` |
| 首次启动自动开启 LAN DHCPv4 | `patches/uci-defaults/99-zte-onu-dhcp` |
| 主题 `model_has_wireless`：无 Wi-Fi 型号（含 f7005mv3）跳过 wireless/iwinfo | `patches/0002-myos-no-wireless.patch` |
| 拒绝原始 FIT/initramfs 升级包 | `patches/0003-zte-reject-raw-fit-sysupgrade.patch` |
| 手动天气城市（移除 IP 自动定位；内置行政区数据精确到区县） | `patches/0004-myos-weather-manual-city.patch`、`patches/0016-myos-weather-district.patch`、`weather/` |
| 主题列表只保留 Mos + Vantage；升级时始终恢复管理员当前主题 | `patches/0005-myos-theme-list-vantage.patch`、`patches/uci-defaults/20-zz-myos-theme-save`、`patches/uci-defaults/99-zz-myos-theme` |
| Vantage 主题注册但不强制切换默认主题 | `patches/0006-vantage-register-without-default.patch` |
| Vantage 下的 MYOS 首页兼容（CSS、布局脚本、外观跟随） | `patches/0007-vantage-myoshome-compat.patch` |
| MYOS 首页细节：标题/品牌资源、非 Wi-Fi 隐藏无线卡片、主题文案 | `patches/0008-myos-home-compat-details.patch` |
| MYOS 样式隔离到内容区、弹窗挂载到内容区、缓存版本更新 | `patches/0009-myos-content-scope.patch` |
| Mos 登录页居中修复 | `patches/0010-myos-login-auth-scope.patch` |
| Mos 侧栏隐藏 Vantage Dashboard 入口 | `patches/0011-myos-hide-vantage-dashboard-menu.patch` |
| Mos 下 `/admin` 与 `/admin/dashboard` 跳转回 `/admin/myos` | `patches/0012-myos-dashboard-route.patch` |
| MYOS 首页读取 ZTE NPU/flowtable 状态 | `patches/0013-myos-zte-acceleration-status.patch` |
| 旧配置升级时开启 NPU flow offload | `patches/uci-defaults/99-zz-zte-flow-offload` |
| LuCI 下拉菜单按可视窗口定位并自动向上展开 | `patches/0014-luci-dropdown-viewport-fit.patch` |
| Mos 卡片内下拉抬升层级，避免被后续卡片遮挡 | `patches/0015-myos-dropdown-layer.patch` |
| 天气手动搜索省/市/区县（本地数据），弹窗居中 | `patches/0016-myos-weather-district.patch`、`weather/china_admin_divisions.json` |
| 首次启动启用 UPnP IGD + PCP/NAT-PMP | `patches/uci-defaults/99-zz-upnp-pcp` |
| ZTE SQM 应用特征库 `oaf.db`（887 应用 / 1466 域名，ZOAF v2） | `oaf/oaf.db` |
| 定制主题/界面/OpenClash 包 | 见 `docs/BUILD.md` |
| 完整 `.config`（含所有开关） | `config/zwrt-f7005mv3-openclash-myos.config` |
| 自制工具：TFTP 接收器、串口代理等 | `tools/` |

## 已知限制

- **无 Wi-Fi、无电话口（POTS）**：F7005MV3 是纯有线 10G PON 光猫。
- **网页版 U-Boot（bootweb）不支持 ZX279133**。
- **initramfs 体积大于 kernel 槽（16 MiB）**，只能 TFTP 引导进内存，不能写进 kernel 分区。
- **UPnP IGD / PCP/NAT-PMP 需要先配置 WAN 接口**；`miniupnpd` 会从 ubus 自动发现 WAN，也可在 LuCI 的 UPnP 页面手动指定外部接口。
- **Vantage Dashboard 在 Vantage 主题下占用 `/admin/dashboard`**；Mos 主题下侧栏不显示该入口，`/admin`、`/admin/dashboard` 会跳回 `/admin/myos`；无 Wi-Fi 设备上 `luci.vantage wireless` 返回空对象，面板按 wired-only 显示。
- **天气城市需要手动选择**，且路由器需能访问 Open-Meteo；城市设置保存在 `luci.main.weather_*`。
- **OpenClash 内核需自行下载**：`luci-app-openclash` 只带界面与脚本，首次使用要在 OpenClash 设置里在线下载 Clash 内核，或手动放到 `/etc/openclash/core/`。
- 原厂系统（`wlan` / `usercfg` / `middle` / `kernel1` / `kernel2` / `osgi1` / `osgi2` / `plugin_data`）会被 249 MiB UBI 布局覆盖，**回退原厂需要事先备份的完整闪存镜像**。
- 主题的 Lua 控制器里有个 `opkg status` 调用，而本系统用 apk 包管理，只影响主题里一处状态显示。

## 备份与回退

刷机前请务必先备份全部只读/校准分区（至少 `u-boot` / `others` / `parameter tags`），方法见 [docs/FLASH-TTL.md](docs/FLASH-TTL.md)。
备份文件包含设备的 MAC/SN/密钥，**不要提交到公开仓库**。

## 免责

刷机有变砖风险，操作前请确认你能接受最坏结果（重刷厂商固件 / 编程器救砖）。
本仓库内容仅用于自有设备的研究与维护。

## 致谢

- [fxfall/ZWRT](https://github.com/fxfall/ZWRT) — ZX279133 的 ImmortalWrt 适配与 F7005MV3 支持
- [zxl8888888888/zte-7015tv3](https://github.com/zxl8888888888/zte-7015tv3) — 本固件的功能与补丁来源
- [zxl8888888888/an7581-Mos](https://github.com/zxl8888888888/an7581-Mos) — MYOS-NEW（Mos）无 Wi-Fi 主题
- [anothaDev/luci-theme-vantage](https://github.com/anothaDev/luci-theme-vantage) — Vantage 主题与 Dashboard
- [vernesong/OpenClash](https://github.com/vernesong/OpenClash) — OpenClash

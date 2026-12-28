# ZTE F7015TV3 — ZWRT 定制固件（MYOS-NEW 无 Wi-Fi 主题 + OpenClash + UPnP/PCP）

基于 [fxfall/ZWRT](https://github.com/fxfall/ZWRT)（ImmortalWrt 25.12 / Linux 7.3 / ZX279133）
为 **中兴 ZXHN F7015TV3（电信 10G PON 光猫，无 Wi-Fi）** 定制的固件。

在官方 ZWRT 基础上加入：

- **MYOS-NEW 无 Wi-Fi 主题**（来自 [zxl8888888888/an7581-Mos](https://github.com/zxl8888888888/an7581-Mos) 的 `luci-theme-myos-new`，v1.2.3-**r12**）
  - r12 针对无 Wi-Fi 机型：状态巡检跳过 `network.wireless` / `iwinfo` 采集，标记 `wireless_supported=false`，前端不再显示无线卡片与无线错误
- **[OpenClash](https://github.com/vernesong/OpenClash) 0.48.002**（替代了之前的 nikki）
- **UPnP IGD + PCP/NAT-PMP**：`miniupnpd-nftables` 2.3.9 + `luci-app-upnp`，首次启动自动启用；LuCI 中文界面
- **升级保护（v4.2）**：拒绝把原始 FIT/initramfs 镜像当 `sysupgrade` 包，避免误刷 `initramfs.itb` 导致 UBI `rootfs` 卷丢失
- **LAN DHCP 默认开启**（上游默认是关闭的，因为板级 `board.json` 为空）

> 上游已同步到 ZWRT `next` 分支 **`770b9f0c`**（2026-12-28，新增 ZXHN G301 支持等）。

## 固件下载

在 [Releases](../../releases) 里下载 `zwrt-f7015tv3-openclash-myos-v4.2-sysupgrade.bin`（约 26 MB）。

| 文件 | 用途 |
| :--- | :--- |
| `zwrt-f7015tv3-openclash-myos-v4.2-sysupgrade.bin` | **正式固件**，LuCI / 系统升级用这个 |
| `zwrt-f7015tv3-openclash-myos-v4.2-initramfs.itb` | 内存版，仅用于 TFTP 引导/救砖（24 MB，**超出 16 MB kernel 槽，不能写入 kernel 分区**） |

校验（release v4.2）：

```
sysupgrade.bin  9c43b62d9cdfddb7db5142c192d5195664d869b1bc762b0121b2d5f00cae56d7  (26,757,388 bytes)
initramfs.itb   3147cce3272cad31350fc6c0d2c336d8a213f4e3cb14051b24162c555e07150c  (24,342,656 bytes)
```

> ⚠️ **`initramfs.itb` 绝不能通过 LuCI / `sysupgrade` 刷写**。它只能通过 TFTP/U-Boot 引导到内存。
> v4.1 及更早版本的 `sysupgrade` 会把原始 FIT 当作内核升级包，创建 UBI `kernel` 卷并删除 `rootfs`，
> 造成内核 panic、无限重启。v4.2 已在升级校验中拒绝原始 FIT/initramfs。
> 如果已经踩到这个坑，恢复步骤见 `docs/TROUBLESHOOTING.md` 第 8 节。

## 硬件与分区

| 项目 | 值 |
| :--- | :--- |
| SoC | ZX279133（双核 A53 + NPU） |
| 内存 / 闪存 | 512 MiB DDR3 / 256 MiB SPI-NAND |
| 网口 | 1× 2.5G（RTL8221B，**就是 lan1**）+ 3× 1G（lan2–lan4） |
| 光口 | GN28L97（XG-PON / 10G-EPON） |
| ZWRT 分区 | `u-boot 3M@0`、`others 2M@0x300000`、`parameter tags 4M@0x500000`、`kernel 16M@0x900000`、`ubi 230M@0x1900000` |

> ⚠️ `parameter tags`（4 MiB）是出厂 SN/MAC/LOID 与光校准数据，**任何情况下都不要擦写**。

## 刷机

### A. 已经跑 ZWRT / OpenWrt（最简单）

LuCI → 系统 → 备份/固件升级 → 选 `…-v4.2-sysupgrade.bin` → **不要勾「保留配置」** → 刷写。
约 45–60 秒后重启，浏览器 `⌘⇧R` 强刷。

### B. 原厂固件、不想拆机

`docs/NO-SERIAL.md` 有完整步骤与设备侧证据：用 webFac v2 工厂模式拿临时 root telnet →
只读备份 → 写 U-Boot env + 把 **15.5 MB 的 initramfs** 放进空闲 kernel2 槽引导进内存版 →
写 env 指向 kernel → `ubiformat` + `sysupgrade -n`。全程不需要 TTL、不需要拆机。

> ⚠️ 关键：`kinit` 槽只有 16 MB，**必须用 15.5 MB 内存版**（`i2.itb` 这类），
> 不能把 24 MB 的 v4 initramfs 塞进去，否则会因截断进入重启循环（需要 TTL 救砖）。

### C. 原厂固件 + TTL 串口

`docs/FLASH-TTL.md`。

## 版本记录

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
| u-boot 分区改为可写（否则内存版里改不了 U-Boot env） | `patches/0001-f7015tv3-u-boot-writable.patch` |
| 首次启动自动开启 LAN DHCPv4 | `patches/uci-defaults/99-zte-onu-dhcp` |
| 首次启动默认选 MYOS-NEW 主题（脚本排序必须在 `99-zx279133-theme` 之后） | `patches/uci-defaults/99-zz-myos-theme` |
| 主题 `model_has_wireless`：无 Wi-Fi 型号跳过 wireless/iwinfo | `patches/0002-myos-no-wireless.patch` |
| 拒绝原始 FIT/initramfs 升级包（v4.2 防误刷） | `patches/0003-zte-reject-raw-fit-sysupgrade.patch` |
| 首次启动启用 UPnP IGD + PCP/NAT-PMP | `patches/uci-defaults/99-zz-upnp-pcp` |
| ZTE SQM 应用特征库 `oaf.db`（887 应用 / 1466 域名，ZOAF v2） | `oaf/oaf.db`（源 `oaf/signatures.src`，转换 `tools/convert_oaf.py`） |
| 加入 `luci-theme-myos-new`（r12 无 Wi-Fi 版，来自 an7581-Mos） | 见 `docs/BUILD.md` |
| 加入 `luci-app-openclash`（0.48.002，来自 vernesong/OpenClash） | 见 `docs/BUILD.md` |
| 关闭 `RUBY_ENABLE_YJIT` | `config/zwrt-f7015tv3-openclash-myos.config` |
| 完整 `.config`（含所有开关） | `config/zwrt-f7015tv3-openclash-myos.config` |
| 自制工具：静态 MTD 擦写/校验器、同端口 TFTP 接收器、串口代理 | `tools/` |

## 已知限制

- **电话口（POTS）没有驱动**。源码 DTS 明确写着 `POTS is not supported by the open-source driver stack`。
- **网页版 U-Boot（bootweb）不支持 ZX279133**。
- **initramfs 24 MB > kernel 槽 16 MB**，只能 TFTP 引导进内存，不能写进 kernel 分区。
- **UPnP IGD / PCP/NAT-PMP 需要先配置 WAN 接口**；`miniupnpd` 会从 ubus 自动发现 WAN，也可在 LuCI 的 UPnP 页面手动指定外部接口。
- **OpenClash 内核需自行下载**：`luci-app-openclash` 只带界面与脚本（约 3 MB），首次使用要在 OpenClash 设置里在线下载 Clash 内核，或手动放到 `/etc/openclash/core/`。
- 原厂系统（kernel1/kernel2/framework/plugin_data）会被 UBI 覆盖，**回退原厂需要厂商完整固件包**。
- 主题的 Lua 控制器里有个 `opkg status` 调用，而本系统用 apk 包管理，只影响主题里一处状态显示。

## 备份与回退

刷机前请务必先备份全部只读/校准分区，方法见 `docs/NO-SERIAL.md` 的「备份」一节。
备份文件包含设备的 MAC/SN/密钥，**不要提交到公开仓库**。

## 免责

刷机有变砖风险，操作前请确认你能接受最坏结果（重刷厂商固件 / 编程器救砖）。
本仓库内容仅用于自有设备的研究与维护。

## 致谢

- [fxfall/ZWRT](https://github.com/fxfall/ZWRT) — ZX279133 的 ImmortalWrt 适配
- [zxl8888888888/an7581-Mos](https://github.com/zxl8888888888/an7581-Mos) — MYOS-NEW（Mos）无 Wi-Fi 主题
- [vernesong/OpenClash](https://github.com/vernesong/OpenClash) — OpenClash
- [Septrum101/zteOnu](https://github.com/Septrum101/zteOnu) — webFac 工厂模式工具
- [qiudz/zte-f7015tv3-telnet-solidify](https://github.com/qiudz/zte-f7015tv3-telnet-solidify) — F7015TV3 webFac 协议分析

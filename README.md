# ZTE F7015TV3 — ZWRT 定制固件（MYOS-NEW 主题 + nikki）

基于 [fxfall/ZWRT](https://github.com/fxfall/ZWRT)（ImmortalWrt 25.12 / Linux 7.3 / ZX279133）
为 **中兴 ZXHN F7015TV3（电信 10G PON 光猫，无 Wi-Fi）** 定制的固件。

在官方 ZWRT 基础上加入：

- **MYOS-NEW 网页控制台**（来自 [zxl8888888888/an7581-HG5585-md-mf](https://github.com/zxl8888888888/an7581-HG5585-md-mf) 的 `luci-theme-myos-new`）
- **[nikki](https://github.com/nikkinikki-org/OpenWrt-nikki) 透明代理**（mihomo 核心 1.19.35）
- **LAN DHCP 默认开启**（上游默认是关闭的，因为板级 `board.json` 为空）

## 固件下载

在 [Releases](../../releases) 里下载 `zwrt-f7015tv3-nikki-myos-v2-sysupgrade.bin`（约 52 MB）。

| 文件 | 用途 |
| :--- | :--- |
| `zwrt-f7015tv3-nikki-myos-v2-sysupgrade.bin` | **正式固件**，LuCI 刷机用这个 |
| `zwrt-f7015tv3-nikki-myos-initramfs.itb` | 内存版，仅用于 TFTP 引导/救砖（48 MB，**超出 16 MB kernel 槽，不能写入 kernel 分区**） |

校验（release v2.0）：

```
sysupgrade.bin  0643ab487524e4b0e219d532798ef191241e06a1f3da56b307dd0a603b86211e
initramfs.itb   5af9898c4a3a991b750825208ca484ebfe1bbf4b315c9a7b9faabb72d1768a05
```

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

LuCI → 系统 → 备份/固件升级 → 选 `…-v2-sysupgrade.bin` → **不要勾「保留配置」** → 刷写。
约 45–60 秒后重启，浏览器 `⌘⇧R` 强刷。

### B. 原厂固件、不想拆机（本仓库实际走通的路径）

`docs/NO-SERIAL.md` 有完整步骤与设备侧证据：用 webFac v2 工厂模式拿临时 root telnet →
只读备份 → 写 U-Boot env + 把 initramfs 放进空闲 kernel2 槽引导进内存版 → 写 env 指向 kernel →
`ubiformat` + `sysupgrade -n`。全程不需要 TTL、不需要拆机。

### C. 原厂固件 + TTL 串口

`docs/FLASH-TTL.md`。

## 本仓库相对上游的改动

| 改动 | 位置 |
| :--- | :--- |
| u-boot 分区改为可写（否则内存版里改不了 U-Boot env） | `patches/0001-f7015tv3-u-boot-writable.patch` |
| 首次启动自动开启 LAN DHCPv4 | `patches/uci-defaults/99-zte-onu-dhcp` |
| 首次启动默认选 MYOS-NEW 主题（脚本排序必须在 `99-zx279133-theme` 之后） | `patches/uci-defaults/99-zz-myos-theme` |
| 加入 `luci-theme-myos-new` | 见 `docs/BUILD.md` |
| 加入 `nikki`、`luci-app-nikki` | 见 `docs/BUILD.md` |
| `mihomo-meta` / `yq-prebuilt` 改为预编译 aarch64 包 | `patches/packages/` |
| nikki 依赖 `yq` 改为 `yq-prebuilt` | `patches/nikki/0001-use-prebuilt-yq.patch` |
| 完整 `.config`（含所有开关） | `config/zwrt-f7015tv3-nikki-myos.config` |
| 自制工具：静态 MTD 擦写/校验器、同端口 TFTP 接收器、串口代理 | `tools/` |

## 已知限制

- **电话口（POTS）没有驱动**。源码 DTS 明确写着 `POTS is not supported by the open-source driver stack`，
  原厂用的是闭源 `slc.ko / usrline.ko / tdm.ko` 那一套，开源栈里没有对应实现。
- **网页版 U-Boot（bootweb）不支持 ZX279133**。通用的 `czghzh/ZTE-BootWeb` 只支持 ZX279131/132，
  ZX279133 的移植只有 F7615MV30 一版，F7015TV3 没有。硬套会按错误分区表写入。
- **initramfs 48 MB > kernel 槽 16 MB**，所以它只能 TFTP 引导进内存，不能写进 kernel 分区。
- 原厂系统（kernel1/kernel2/framework/plugin_data）会被 UBI 覆盖，**回退原厂需要厂商完整固件包**，
  本仓库的备份只覆盖 u-boot/others/parameter tags/wlan/usercfg/dbus。
- 主题的 Lua 控制器里有个 `opkg status` 调用，而本系统用 apk 包管理，只影响主题里一处状态显示。
- `mihomo` / `yq` 是预编译二进制（原因见 `docs/BUILD.md` 的 arm64 Go bootstrap 说明）。

## 备份与回退

刷机前请务必先备份全部只读/校准分区，方法见 `docs/NO-SERIAL.md` 的「备份」一节。
备份文件包含设备的 MAC/SN/密钥，**不要提交到公开仓库**。

## 免责

刷机有变砖风险，操作前请确认你能接受最坏结果（重刷厂商固件 / 编程器救砖）。
本仓库内容仅用于自有设备的研究与维护。

## 致谢

- [fxfall/ZWRT](https://github.com/fxfall/ZWRT) — ZX279133 的 ImmortalWrt 适配
- [zxl8888888888/an7581-HG5585-md-mf](https://github.com/zxl8888888888/an7581-HG5585-md-mf) — MYOS-NEW 主题
- [nikkinikki-org/OpenWrt-nikki](https://github.com/nikkinikki-org/OpenWrt-nikki) — nikki
- [Septrum101/zteOnu](https://github.com/Septrum101/zteOnu) — webFac 工厂模式工具
- [qiudz/zte-f7015tv3-telnet-solidify](https://github.com/qiudz/zte-f7015tv3-telnet-solidify) — F7015TV3 webFac 协议分析

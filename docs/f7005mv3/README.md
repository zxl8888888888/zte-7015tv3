# ZTE F7005MV3 机型说明

F7005MV3（中兴 ZXHN F7005MV3，中国移动 10G PON 光猫，无 Wi-Fi，双 USB）与 F7015TV3 共用同一套 ZWRT 定制固件功能、补丁和发布版本。

共享功能、当前固件下载与校验值、完整版本记录、相对上游的改动见仓库根目录的 [README](../../README.md)；编译步骤见 [编译说明](../BUILD.md)。

## 机型配置

| 项目 | 值 |
| :--- | :--- |
| 目标配置 | `config/zwrt-f7005mv3-openclash-myos.config`，`CONFIG_TARGET_PROFILE="DEVICE_zte_f7005mv3"` |
| 机型补丁 | `patches/0001-f7005mv3-u-boot-writable.patch` |
| 无 Wi-Fi 名单 | 共享 `patches/0002-myos-no-wireless.patch`，已包含 `f7005mv3` |
| 发布文件名 | `zwrt-f7005mv3-openclash-myos-<版本>-sysupgrade.bin`、`…-initramfs.itb` |

三个型号（F7015TV3 / F7005MV3 / F7615UV3b）共用同一批功能补丁和同一版本号；构建时分别使用各自的 `.config` 和产物名，具体见 [编译说明](../BUILD.md)。带 Wi-Fi 的 F7615UV3b 见 [../f7615uv3b/README.md](../f7615uv3b/README.md)。

## 硬件与分区

| 项目 | 值 |
| :--- | :--- |
| SoC | ZX279133（双核 A53 + NPU） |
| 内存 / 闪存 | 512 MiB DDR3 / 256 MiB SPI-NAND（SkyHigh） |
| 网口 | 1× 2.5G（RTL8221B，**lan1**）+ 3× 1G（lan2–lan4） |
| USB | 1× USB 3.0 + 1× USB 2.0；镜像带 `kmod-usb-storage` / `kmod-usb-storage-uas` / `kmod-usb-ledtrig-usbport` |
| 光口 | GN28L96 / GN28L97 BOSA（XG-PON） |
| ZWRT 分区 | `u-boot 3M@0`、`others 2M@0x300000`、`parameter tags 2M@0x500000`、`kernel 16M@0x700000`、`ubi 233M@0x1700000` |

> ⚠️ `parameter tags`（2 MiB @ 0x500000）是出厂 SN/MAC/LOID 与光校准数据，**任何情况下都不要擦写**。

## 刷机

### 已经跑 ZWRT / 本固件

LuCI → 系统 → 备份/固件升级，选择 `zwrt-f7005mv3-openclash-myos-<版本>-sysupgrade.bin`，建议保留配置。覆盖安装前请确认设备已是 249 MiB 分区布局（`16 MiB kernel @ 0x700000 + 233 MiB ubi @ 0x1700000`）。

> **已经是旧分区版（`8M + 145M @ 0x6700000`）的 ZWRT 设备必读**：此前刷过旧版小分区的机器，**严禁在旧系统内直接执行 `sysupgrade` 升级到 249 MiB 大分区版本**。必须重新通过 TTL 进入 U-Boot，先引导内存版，再在升级重启时进入 U-Boot 更新并保存大分区环境变量。完整步骤见 [FLASH-TTL.md](FLASH-TTL.md)。原厂未刷过的设备可直接走下方免拆流程。

### 原厂固件（免拆优先）

原厂 F7005MV3 首次刷入可走免拆流程（webFac **80 端口** → 临时 telnet root → 全分区备份 → bootweb/initramfs/U-Boot env → 内存版 sysupgrade），已在中国移动原厂 `V2.3.0P1T11` / U-Boot `V2.0.0P1N19` 上实机验证。完整步骤、偏移和 U-Boot env 见 [NO-SERIAL.md](NO-SERIAL.md)。

> bootweb 需要在原厂阶段写入 `others` 尾部；刷成 ZWRT 后该分区对 Linux 只读。若原厂 webFac 被封堵，或设备已经处于旧 `8M + 145M` 布局，请用下面的 TTL 兜底流程。

### 原厂固件（TTL + TFTP 兜底）

原厂首次刷入的 TTL 兜底步骤见 [FLASH-TTL.md](FLASH-TTL.md)：TTL 打断 U-Boot → TFTP 引导 initramfs → 格式化 UBI 并刷入正式 sysupgrade → 在 U-Boot 保存 249 MiB 分区环境变量。

### 升级保护

- 只能通过 LuCI / `sysupgrade` 刷 `…-sysupgrade.bin`。
- `initramfs.itb` 仅用于 TFTP/U-Boot 引导进内存，**绝不能**当 sysupgrade 包刷写；v4.2 起固件也会在升级校验阶段拒绝原始 FIT/initramfs。
- 常见刷机问题见 [TROUBLESHOOTING.md](TROUBLESHOOTING.md)，2.5G / NPU offload 说明见共享的 [NETWORK-PERFORMANCE.md](../NETWORK-PERFORMANCE.md)。

## 机型相关文档

- [NO-SERIAL.md](NO-SERIAL.md)：原厂免拆刷机（webFac 80 端口、全分区备份、bootweb、内存版 sysupgrade）
- [FLASH-TTL.md](FLASH-TTL.md)：TTL + TFTP 兜底首次刷机、分区环境变量与回退
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md)：启动、主题、刷机与常见问题
- [编译说明](../BUILD.md)：三个型号的完整编译步骤
- [仓库根 README](../../README.md)：功能、下载、版本记录与致谢

## 来源记录

F7005MV3 的 v4.9 适配最初维护在独立的 `zxl8888888888/zte-7005mv3` 仓库（原始 v4.9 提交 `b9b3704`），2026-12-31 起合并进本仓库，后续与 F7015TV3 同步编译、同步版本发布。

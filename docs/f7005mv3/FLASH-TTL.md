# ZTE F7005MV3 刷 ZWRT（ImmortalWrt / ZX279133）TTL 刷机教程

> 本文是 **TTL + TFTP 兜底流程**。原厂 F7005MV3 可优先尝试免拆流程（webFac 80 端口 → 临时 telnet → 全分区备份 → bootweb/initramfs → sysupgrade），见 [NO-SERIAL.md](NO-SERIAL.md)。如果 webFac 被封堵或设备已经处于旧 `8M + 145M` 布局，再使用本文方法。

- **适用机型**：ZTE ZXHN F7005MV3（中国移动，HW V3.0，`vid=5`）
- **Target Profile**：`zte_f7005mv3`
- **硬件规格**：`ZX279133`（`133s` 安全启动，双核 A53）、512 MiB DDR、256 MiB SkyHigh SPI-NAND、10G XG-PON + 1× 2.5G (`RTL8221B`) + 3× 1G + 双 USB
- **引导特点**：**`249 MiB` 大空间 `nand-ubi` 方案**（`16 MiB kernel @ 0x700000` + `233 MiB ubi @ 0x1700000`，裸 FIT `config-1`），**首次刷机需修改并保存 U-Boot 环境变量**

> 本教程同步自 ZWRT 上游 `docs/flashing/ttl-flash-f7005mv3.md`，并把固件文件名替换为本仓库 Release 名称。

---

## 一、所需固件文件

| 用途 | 文件名 |
| :--- | :--- |
| **1. 内存引导包**（放进 TFTP 目录） | `zwrt-f7005mv3-openclash-myos-v4.9-initramfs.itb` |
| **2. 正式持久化包**（在内存版中刷入） | `zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin` |

> [!CAUTION]
> **旧分区版（`8M + 145M @ 0x6700000`）用户必读**：此前刷过旧版小分区的机器，**严禁在旧系统内直接执行 `sysupgrade` 升级到当前 249 MiB 大分区版本**！必须重新接入 TTL 进入 U-Boot，按本文第 2~4 步先通过 `initramfs.itb` 刷入新版固件，再在升级重启时进入 U-Boot 更新并保存 249 MiB 分区环境变量。

---

## 二、硬件连接与网络准备

1. **TTL 串口接线**：使用 **3.3V** USB-TTL，仅接 `TX` / `RX` / `GND`（**严禁接 `VCC`**）。
   串口终端参数：**115200 8N1**，流控 `None`。
2. **电脑静态 IP 与 TFTP**：网线直连电脑与光猫网口，电脑设为静态 IP `192.168.1.100/24`（网关 `192.168.1.1`）。
   启动 TFTP 服务端并将 `zwrt-f7005mv3-openclash-myos-v4.9-initramfs.itb` 放入根目录，放行防火墙 **UDP 69** 端口。

---

## 三、TTL + TFTP 完整刷机步骤（先内存升级，后改 U-Boot 环境变量）

### 第 1 步：中断进入 U-Boot 并留档原厂环境（暂不修改 `env`）

1. 打开串口终端，给光猫通电。
2. `bootdelay=1`，通电瞬间连续快速按 **回车 / 空格 / `Ctrl+C`** 打断至 `=>` 或 `ZTE>` 提示符。
3. 先保存原厂环境变量与分区表日志备查（**此处切勿修改或执行 `saveenv`**）：
   ```text
   printenv
   mtd list
   ```

### 第 2 步：不改环境变量，先 TFTP 加载并启动内存版固件

*(ZWRT 内核固定按设备树分区表挂载，不依赖 U-Boot `mtdparts`；此处临时设置 IP 仅对当次会话生效，**请勿执行 `saveenv`**。若内存版异常，直接断电重启即可无损回原厂。)*

```text
setenv ipaddr 192.168.1.1
setenv serverip 192.168.1.100
ping 192.168.1.100
tftpboot 0x88000000 zwrt-f7005mv3-openclash-myos-v4.9-initramfs.itb
bootm 0x88000000#config-1
```

等待跑码完成进入内存版，确认网口可正常访问后，先执行 `cat /proc/mtd` 核对分区并备份前 3 个只读原厂分区（`mtd0`/`mtd1`/`mtd2`）。

```sh
cat /proc/mtd
mkdir -p /tmp/bk
for i in 0 1 2; do dd if=/dev/mtd$i of=/tmp/bk/mtd$i.bin 2>/dev/null; done
ls -l /tmp/bk; md5sum /tmp/bk/*.bin
```

把备份拉到电脑（**备份没落地到电脑之前，不要执行第 3 步**）：

```sh
# 在你的电脑上执行（内存版默认开了 dropbear）
scp -O root@192.168.1.1:/tmp/bk/*.bin ./f7005mv3-backup/
```

### 第 3 步：在内存版中格式化 `mtd4` UBI 并刷入正式固件

将 `zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin` 上传至光猫 `/tmp/`（可通过 `scp` 或先打开 LuCI），核对 `grep '"ubi"' /proc/mtd` 为 `mtd4` 后在串口或 SSH 中执行：

```bash
ubidetach -m 4 2>/dev/null || true
ubiformat /dev/mtd4 -y
sysupgrade -n /tmp/zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin
```

> ⚠️ 只能刷 `…-sysupgrade.bin`。**不要把 `initramfs.itb` 当 sysupgrade 包刷写**（本固件会在升级校验阶段拒绝原始 FIT）。

### 第 4 步：升级重启时中断进入 U-Boot，设置并保存 249 MiB 大分区环境变量

`sysupgrade` 刷写完成后会自动触发重启；**在串口出现 U-Boot 启动提示的瞬间立即连按回车 / 空格 / `Ctrl+C` 打断进入 U-Boot**，依次执行以下命令设置并保存 `mtdparts` 与 `bootcmd`（注意单引号完整复制）：

```text
setenv mtdparts 'mtdparts=spi-nand0:256m@0x0(whole flash),3m@0x0(u-boot),2m@0x300000(others),2m@0x500000(parameter tags),16m@0x700000(kernel),233m@0x1700000(ubi)'
setenv bootcmd 'mtd read kernel 0x88000000; bootm 0x88000000#config-1'
mtd list
saveenv
reset
```

*(等价裸片偏移写法：`setenv bootcmd 'mtd read spi-nand0 0x88000000 0x700000 0x1000000; bootm 0x88000000#config-1'`)*

执行 `reset` 后光猫将直接引导进入正式系统；后续日常升级可直接在 LuCI **系统 → 备份与升级** 上传 `zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin`。

---

## 四、防变砖红线与回退说明

| 分区名 | 起始偏移 | 大小 | 说明 |
| :--- | :--- | :--- | :--- |
| `u-boot` (`mtd0`) | `0x00000000` | `3 MiB` | 含 `133s` 安全启动链与 `0x280000` U-Boot 环境（RO，严禁擦写） |
| `others` (`mtd1`) | `0x00300000` | `2 MiB` | 原厂扩展区（RO，严禁擦写） |
| `parameter tags` (`mtd2`) | `0x00500000` | `2 MiB` | 含 MAC / SN / LOID 与 `bob_GN28L96_gpon.bin` 光校准（RO，严禁擦写） |
| `kernel` | `0x00700000` | `16 MiB` | ZWRT 裸 FIT 内核槽（`config-1`） |
| `ubi` | `0x01700000` | `233 MiB` | `rootfs` + `rootfs_data` |

> [!WARNING]
> **回退原厂说明**：249 MiB 方案回收了原厂 `wlan`、`usercfg`、`middle`、`kernel1`、`kernel2`、`osgi1`、`osgi2`、`plugin_data` 空间，因此刷入后不可直接执行 `zxboot` 切回原厂系统；如需还原原厂，必须恢复事先备份的完整闪存镜像并执行 `setenv bootcmd zxboot && saveenv`。

> 注：本固件把 DTS 里的 `u-boot` 分区设为可写（`patches/0001-f7005mv3-u-boot-writable.patch`，与 F7015TV3 固件一致），用于在内存版里更新 U-Boot 环境变量；**这不会自动改写任何分区，正常刷机流程不需要也不应该手动擦写 `mtd0`/`mtd1`/`mtd2`**。

---

## 五、验证

- 系统启动后 `http://192.168.1.1` → LuCI 中文界面（默认 root，首次登录设置密码）
- 2.5G 口（lan1）、3× 1G 口（lan2–lan4）协商正常
- `cat /proc/mtd` 与第四节分区表一致
- 光口：LuCI → ZTE PON 页面看 O1–O5 状态、光功率、注册成功
- `dmesg | grep -iE 'npu|pon|phy'`
- 无 Wi-Fi 机型：Mos 首页不显示无线卡片与无线错误提示

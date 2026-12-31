# ZTE F7015TV3 刷 ZWRT（ImmortalWrt / ZX279133）操作手册

> 本文针对 F7015TV3；F7005MV3 的首次刷机流程见 [f7005mv3/FLASH-TTL.md](f7005mv3/FLASH-TTL.md)。

> 目标机：ZTE ZXHN F7015TV3（中国电信，无 Wi-Fi，10G PON）
> SoC：ZX279133（双核 A53 1.0GHz + NPU），512 MiB DDR，256 MiB SPI-NAND
> 网口：1× 2.5G（RTL8221B，MDIO0 PHY1）+ 3× 1G
> 光口：GN28L97（XG-PON / 10G-EPON）

本机在 ZWRT 中对应 Target Profile：`zte_f7015tv3`

| 项目 | 值 |
| :--- | :--- |
| kernel 槽 | `16 MiB @ 0x00900000`（裸 FIT，`config-1`） |
| ubi 槽 | `230 MiB @ 0x01900000`（`rootfs` + `rootfs_data`） |
| 只读保留 | `0x000000..0x00900000`（u-boot / others / 4 MiB parameter tags） |
| 尾部保留 | 最后 `1 MiB`（BBT 坏块表） |

> ⚠️ 前置红线：**4 MiB `parameter tags` 绝不能擦**（出厂 MAC/SN/LOID + BOSA 光校准）。擦掉后光口无法注册，且无法恢复。

---

## 0. 准备物

- [ ] 固件产物（编译输出）
  - `zwrt-zte-zx279133-zte_f7015tv3-initramfs.itb`（内存运行版）
  - `zwrt-zte-zx279133-zte_f7015tv3-squashfs-sysupgrade.bin`（持久化包）
- [ ] 3.3V USB-TTL（CH340 / CP2102 / FT232），**只接 TX / RX / GND，严禁接 VCC**
- [ ] 网线一根（电脑 ↔ 光猫 **LAN1**，先别插 2.5G 口）
- [ ] TFTP 服务端（macOS 用 `dnsmasq --enable-tftp` 或 `tftpd`），放行 **UDP 69**

## 1. 接线与串口

1. 拆机，找到板载 4 针 TTL 焊盘（板背二维码附近）。
2. 串口参数：`115200 8N1`，无硬件/软件流控。
3. 板边方框第 1 脚为 3.3V（**悬空**），中间两脚 TXD/RXD（收不到字就对调），第 4 脚 GND。
4. macOS 串口工具：`screen /dev/cu.usbserial-XXXX 115200`

## 2. 电脑网络

```
IP:      192.168.1.100   (按实际网卡 IP 替换)
掩码:    255.255.255.0
网关:    192.168.1.1
```

> ⚠️ U-Boot 里的 `serverip` 必须**等于这台电脑网口的实际 IP**。本机当前为 `192.168.1.100`，
> 因此下文命令中的 `setenv serverip 192.168.1.100` 需按实际值替换。

TFTP 根目录 = 固件所在目录 `~/zwrt-build/out`：

```bash
sudo /usr/libexec/tftpd -i -l -s ~/zwrt-build/out
```

> 分区表来源：ZWRT 内核 DTS 内已用 `fixed-partitions` 固定声明
> `u-boot / others / parameter tags / kernel / ubi`，因此内存版的 `/proc/mtd`
> 会直接显示上表布局，不依赖原厂 U-Boot 的 `mtdparts`。

## 3. U-Boot 中 TFTP 引导内存版

上电瞬间在串口连敲回车打断 `bootdelay`，进入 `=>`：

```text
setenv ipaddr 192.168.1.1
setenv serverip 192.168.1.100
tftpboot 0x88000000 zwrt-zte-zx279133-zte_f7015tv3-initramfs.itb
bootm 0x88000000#config-1
```

- 出现 `T T T` = TFTP 没通（防火墙 / IP / 目录）。
- 此阶段**不要**执行 `saveenv`。

## 4. 内存版：核对分区 + 全量备份

用网线进 `http://192.168.1.1`（root / 无密码），或 `ssh root@192.168.1.1`。

```sh
cat /proc/mtd
```

逐项核对与下表一致（偏移以 `.mk` 定义为准，若实物不同，**以实物为准并停止后续擦写**）：

| MTD | 名称 | 偏移 | 大小 | 处理 |
| :--- | :--- | :--- | :--- | :--- |
| mtd0 | u-boot | 0x00000000 | 3 MiB | 只读，禁擦 |
| mtd1 | others | 0x00300000 | 2 MiB | 只读，禁擦 |
| mtd2 | parameter tags | 0x00500000 | 4 MiB | 只读，禁擦 |
| — | kernel | 0x00900000 | 16 MiB | 可写 |
| — | ubi | 0x01900000 | 230 MiB | 可写 |
| — | bbt_reserved | 0x0ff00000 | 1 MiB | 只读，禁擦 |

备份（**必做**）：

```sh
mkdir -p /tmp/bk
for i in 0 1 2 3 4 5; do
  dd if=/dev/mtd$i of=/tmp/bk/mtd$i.bin 2>/dev/null
done
ls -l /tmp/bk
md5sum /tmp/bk/*.bin
```

把备份拉到电脑（内存版默认开了 dropbear）：

```sh
# 在你的 Mac 上执行
scp -O root@192.168.1.1:/tmp/bk/*.bin ./f7015tv3-backup/
```

> 备份没落地到电脑之前，**不要**执行第 5 步。

## 5. 刷入持久化固件

进入内存版后先核对并格式化 ubi 分区（**实机教程要求，不可跳过**）：

```sh
cat /proc/mtd
# 应为 5 个：mtd0 u-boot / mtd1 others / mtd2 parameter tags / mtd3 kernel(0x01000000) / mtd4 ubi(0x0e600000)
ubinfo -a
ubidetach -m 4
ubiformat /dev/mtd4 -y
```

然后刷入正式包：

```sh
# 在内存版里
scp zwrt-zte-zx279133-zte_f7015tv3-squashfs-sysupgrade.bin root@192.168.1.1:/tmp/
grep '"ubi"' /proc/mtd        # 确认 ubi 卷名
sysupgrade -n /tmp/zwrt-zte-zx279133-zte_f7015tv3-squashfs-sysupgrade.bin
```

`sysupgrade -n` 会重启。

## 6. 重启时改 U-Boot 环境变量（绕过 zxboot 验签）

设备重启时再次打断进 `=>`，然后（**数值待用实物 `/proc/mtd` 核对**）：

以下为 F7015TV3 实机验证过的原文（来源见文末）：

```text
setenv mtdparts 'mtdparts=spi-nand0:256m@0x0(whole flash),3m@0x0(u-boot),2m@0x300000(others),4m@0x500000(parameter tags),16m@0x900000(kernel),230m@0x1900000(ubi)'
setenv bootcmd 'mtd read kernel 0x88000000; bootm 0x88000000#config-1'
saveenv
```

> 改 env 前先 `printenv` 存一份原厂环境变量（拍照/串口日志留档），方便回退。

## 7. 验证

- 系统启动后 `http://192.168.1.1` → LuCI 中文界面（root / 无密码，首次登录设置密码）
- 2.5G 口、3× 1G 口协商正常
- `cat /proc/mtd` 与第 4 步一致
- 光口：LuCI → ZTE PON 页面看 O1–O5 状态、光功率、注册成功
- `dmesg | grep -iE 'npu|pon|phy'`

## 8. 回退原厂

需要原厂 `kernel`/`framework` 分区备份 + 原厂 `mtdparts`/`bootcmd`，因此在第 6 步前务必把 `printenv` 输出和 mtd0–5 备份保存到电脑。

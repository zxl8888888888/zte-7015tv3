# 免拆机刷机（webFac v2 → telnet → env → kernel2 → sysupgrade）

> 本文仅适用于 F7015TV3。F7005MV3 也有免拆流程：见 [f7005mv3/NO-SERIAL.md](f7005mv3/NO-SERIAL.md)（其移动版 webFac 在 80 端口，流程、分区偏移和 bootcmd 与本机不同）。F7005MV3 的 TTL 兜底见 [f7005mv3/FLASH-TTL.md](f7005mv3/FLASH-TTL.md)。

本文件记录的是**实际走通**的路径：原厂固件、不接 TTL、不拆机，最终刷成持久化 ZWRT。
每一步都有对应的设备侧证据，按顺序做即可。

> 设备：ZTE ZXHN F7015TV3（电信），原厂 `V4.3.0P1T1` / U-Boot `V4.3.0P1N16`
> 工具链：macOS（Linux 同理），Python 3.9+，不需要 root/sudo

## 0. 前提

- 电脑网线直连光猫 LAN 口（光猫 192.168.1.1，电脑用静态 192.168.1.100/24 或 DHCP）
- 光猫已恢复出厂（这样普通管理密码是标签上的默认值，超级密码 `nE7jA%5m` 也可能有效）
- 否则先跑 `docs/` 外的 telnet 固化工具（见文末参考）

## 1. 拿临时 root telnet（webFac 工厂模式）

F7015TV3 的 8080 端口返回的是 **webFac v2**（`newrand=`），不是 v3（`re_rand=`）。
用 [zteOnu](https://github.com/Septrum101/zteOnu)：

```bash
git clone https://github.com/Septrum101/zteOnu && cd zteOnu
go build -o zteonu .
# 用电脑真实网卡的 MAC（不要让它自动探测，实测会拿到 02:00:00:00:00:00）
./zteonu -i 192.168.1.1 -m <你电脑网卡的MAC>
```

成功会打印 `temp user: xxx pass: yyy` 并提示 `telnet verified`。

> 注意：`webFac` 会校验电脑网卡的二层 MAC（ARP 层），所以电脑必须和光猫在同一二层网段，
> 不能隔着路由器 NAT。临时账号重启后失效。

## 2. 只读备份（必做）

原厂分区表（`cat /proc/mtd` 实测，13 个分区）：

```
mtd1 u-boot 3M      mtd2 others 2M        mtd3 parameter tags 4M
mtd4 wlan 4M        mtd5 usercfg 8M       mtd6 framework 16M
mtd7 framework1 16M mtd8 dbus 2M          mtd9 kernel1 48M
mtd10 kernel2 48M   mtd11 plugin_data 104M mtd12 rootfs1  mtd13 rootfs2
```

**至少备份**：`mtd1/2/3/4/5/8`（含 U-Boot/env、出厂参数、校准）。

原厂 busybox 没有 `nc` / `dd`，但有 `tftp`、`gzip`、`md5sum`，且 `tftp` 支持**指定端口**，
所以不需要你开 TFTP 服务在 69 端口：

```bash
# 电脑上：同端口应答的 TFTP 接收器（默认端口 6900）
python3 tools/tftp_recv2.py <电脑IP> 6900 ./onu_backup
# 电脑上：另一个终端，走 telnet 批量 gzip + tftp 上传
ONU_USER=<临时账号> ONU_PASS=<临时密码> PC_IP=<电脑IP> python3 tools/backup_driver.py
```

如果手动做，设备侧每条是：

```sh
cat /dev/mtd1 | gzip -1 > /tmp/b.gz
tftp -p -l /tmp/b.gz -r mtd1_u-boot.gz 192.168.1.100 6900
md5sum /tmp/b.gz
```

注意事项：

- `/tmp` 只有 **35 MB**（tmpfs），大分区必须压缩后再传，或者分块；
- `usercfg` 在运行时会被改写，两次读的 md5 可能不同——用「压缩包 md5 对账」判断传输是否完整；
- 备份完成后在电脑上核对大小（`gzip -dc | wc -c` 应等于分区大小）。

## 3. 解析原厂 U-Boot 环境变量

备份的 `mtd1_u-boot` 里，环境变量在 **`0x280000`**，长度 `0x20000`，CRC32 有效、**明文**：

```
bootcmd=zxboot
bootargs=console=ttyAMA0,115200n8 ... root=/dev/mtdblock12 ro rootfstype=jffs2 mem=512
mtdparts=mtdparts=spi-nand0:256m@0x0(whole flash),3m@0x0(u-boot),2m@0x300000(others),
         4m@0x500000(parameter tags),4m@0x900000(wlan),8m@0xd00000(usercfg),
         16m@0x7700000(framework),16m@0x8700000(framework1),2m@0x1500000(dbus),
         48m@0x1700000(kernel1),48m@0x4700000(kernel2),104m@0x9700000(plugin_data),...
```

原厂是 `bootcmd=zxboot`（芯片级安全启动会验签 kernel1），
所以直接写未签名的 ZWRT 内核是起不来的，必须先改 `bootcmd` 指向裸 FIT。

**`kernel2`（48 MB @ 0x4700000）是空闲的**，用它做可逆的第一步。

## 4. 写入 initramfs 并改 env（第一次进内存版）

原厂系统没有 `flash_erase` / `nandwrite`，需要自己编一个静态 aarch64 的擦写工具
（`tools/flasher.c`，支持 `erase` / `write` / `verify`，走 `MEMERASE` + `write()`）：

```bash
docker exec <openwrt-build-container> \
  aarch64-openwrt-linux-musl-gcc -static -O2 -s -o flasher flasher.c
```

再把 `initramfs.itb` 和 `flasher` 用 scp/ssh 管道推进设备 `/tmp`。

构造新 env：保持其余变量不变，只改两处——把 `kernel2` 拆出 `kinit`，
并把 `bootcmd` 改成先引导 `kinit`（失败回落原厂）：

```
mtdparts=...，16m@0x4700000(kinit),32m@0x5700000(krest),...
bootcmd=mtd read kinit 0x88000000; bootm 0x88000000#config-1; zxboot
```

> 为什么要拆：`mtd read kernel2` 会按分区大小读 48 MB，而加载地址 `0x88000000` 后 48 MB
> 会越过 512 MB DDR 末尾，所以必须把 kernel2 缩成 16 MB 的 `kinit` 只读 16 MB。

env 结构：`4 字节 CRC32(小端) + "key=value\0" ... + "\0" + 0x00 填充到 0x20000`，
**CRC 覆盖整个 0x1FFFC 数据区（含填充）**。用 Python `zlib.crc32` 生成并回读校验。

设备侧：

```sh
# kernel2 槽（mtd10）前 16 MB
/tmp/flasher erase /dev/mtd10 0 0x1000000
/tmp/flasher write /dev/mtd10 0 /tmp/initramfs.itb
/tmp/flasher verify /dev/mtd10 0 /tmp/initramfs.itb
# env
/tmp/flasher erase /dev/mtd1 0x280000 0x20000
/tmp/flasher write /dev/mtd1 0x280000 /tmp/env.bin
/tmp/flasher verify /dev/mtd1 0x280000 /tmp/env.bin
sync; reboot
```

重启后会进入 ZWRT 内存版（**不改闪存里的原厂系统**，随时可把 env 改回 `zxboot` 回原厂）。

## 5. ZWRT 内存版里有一个坑：u-boot 分区是只读的

ZWRT 的 DTS 给 `u-boot` 分区加了 `read-only;`，所以内存版里 `dd if=/dev/zero of=/dev/mtd0`
会 `Permission denied`，没法再改 env。

解决：重新编译一版 **u-boot 分区可写** 的 initramfs（`patches/0001-f7015tv3-u-boot-writable.patch`），
再用上一步同样的方法写进 `kinit` 槽，重启进新镜像。之后才能写 env。

## 6. 写入最终 env + 格式化 UBI + sysupgrade（不可逆）

最终 env：

```
mtdparts=spi-nand0:256m@0x0(whole flash),3m@0x0(u-boot),2m@0x300000(others),
         4m@0x500000(parameter tags),16m@0x900000(kernel),16m@0x4700000(kinit)
bootcmd=mtd read kernel 0x88000000; bootm 0x88000000#config-1;
        mtd read kinit 0x88000000; bootm 0x88000000#config-1
```

然后（在内存版 ZWRT 里）：

```sh
ubidetach -m 4
ubiformat /dev/mtd4 -y            # 擦掉 25MB–255MB，原厂系统随之消失
sysupgrade -n /tmp/sysupgrade.bin
```

`sysupgrade` 会写 kernel 到 `0x900000`、在 ubi 里建 `rootfs`/`rootfs_data` 卷，然后重启。

验证（重启后）：

```sh
uname -sr                              # Linux 7.3.8
df -h / /overlay                       # overlayfs:/overlay，/dev/ubi0_1
cat /proc/mtd                          # u-boot/others/parameter tags/kernel/ubi
cat /etc/openwrt_release | head -4     # DISTRIB_ID='ZWRT'
```

## 7. 已知限制 / 坑

- **DHCP 默认关闭**：镜像里 `15_odhcpd` 只在 `board.json` 有 `protocol=static` 时才开 DHCP，
  而这块板 `board.json` 是 `{}`，所以默认 `dhcpv4=disabled`。本仓库用
  `99-zte-onu-dhcp` 修正（见 README）。
- **主题被覆盖**：`99-myos-new` 会被 ZWRT 自带的 `99-zx279133-theme` 覆盖回 design，
  本仓库用排序更后的 `99-zz-myos-theme` 修正。
- `mtd5 usercfg` 运行时会被改写，备份 md5 可能对不上，属正常现象。
- `webFac` 需要电脑与光猫同二层；隔着路由器不会成功。
- 若不小心把 env 写坏（CRC 错），U-Boot 会回落内置默认环境，通常会继续启动原厂系统。

## 参考

- [Septrum101/zteOnu](https://github.com/Septrum101/zteOnu)
- [qiudz/zte-f7015tv3-telnet-solidify](https://github.com/qiudz/zte-f7015tv3-telnet-solidify)（webFac 协议分析）
- [F7015TV3 刷 OpenWrt 实机教程](https://f78fk.blogspot.com/2026/12/f7015tv3openwrt.html)

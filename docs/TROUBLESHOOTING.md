# 排错记录（实测）

> 本文主要记录 F7015TV3 及同平台的实测；F7005MV3 对应的机型与刷机排错见 [f7005mv3/TROUBLESHOOTING.md](f7005mv3/TROUBLESHOOTING.md)。

## 1. DHCP 拿不到地址

**现象**：刷完 ZWRT 后电脑设 DHCP 一直 169.254.x.x。

**原因**：镜像里的 `/etc/uci-defaults/15_odhcpd` 只有在 `board.json` 的 LAN protocol 是
`static` 时才把 `dhcpv4` 设为 `server`；F7015TV3 的 `board.json` 是空的 `{}`，
于是 `V4MODE=disabled`，dnsmasq 只做 DNS。

**处理**（本仓库已内置 `99-zte-onu-dhcp`，全新刷机自动生效）：

```sh
uci set dhcp.lan.dhcpv4='server'
uci commit dhcp
/etc/init.d/dnsmasq restart
# 验证
netstat -lnu | grep ':67'
grep dhcp-range /var/etc/dnsmasq.conf.*
```

## 2. MYOS 主题刷完不生效（回到 design）

**现象**：`uci get luci.main.mediaurlbase` 仍是 `/luci-static/design`，即使没勾「保留配置」。

**原因**：`/etc/init.d/boot` 按**文件名排序** source `/etc/uci-defaults/*`。顺序是

```
30_luci-theme-design      → 设 design
99-myos-new               → 设 myos-new
99-zx279133-theme         → 全新安装时强制改回 design
```

`m` < `z`，所以板级脚本总在后面覆盖。

**处理**（本仓库已内置 `99-zz-myos-theme`，排序在 `99-zx279133-theme` 之后）：

```sh
uci set luci.themes.MYOS_NEW='/luci-static/myos-new'
uci set luci.main.mediaurlbase='/luci-static/myos-new'
uci commit luci
/etc/init.d/rpcd restart; /etc/init.d/uhttpd restart
```

浏览器要 `⌘⇧R` 强刷。

## 3. 2.5G 口在哪

**它就是 `lan1`**（DTS 里 `&nppt { label = "lan1"; phy-handle = <&rtl8221b>; }`，
PHY ID `001c:c849`）。`lan2–lan4` 是板载 1G PHY（`84b9:5032`）。DTS 默认把四个口都放进 `br-lan`。
之前看到 lan1 down 是因为线插在了 1G 口上。

## 4. 电话口（POTS）没反应

**没有驱动**，不是配置问题：

- DTS 注释：`POTS is not supported by the open-source driver stack.`
- `lsmod` 无 `si32*/tdm/slc`，`dmesg` 无 slic/pots 关键字，`/proc/device-tree` 无对应节点，
  i2c 上也没探测到 SLIC（板载 `Si32192FM1`）
- 原厂用闭源 `slc.ko / usrline.ko / tdm.ko / voip_codec.ko`

ZWRT 下无法启用；需要固话只能回原厂或外接 ATA。

## 5. 想装网页版 U-Boot（bootweb）

不要把其它机型的 bootweb 镜像套到 F7015TV3：`czghzh/ZTE-BootWeb` 只支持 ZX279131/ZX279132，F7615MV30、F7005MV3 的 bootweb 镜像分区表也与本机不同，硬套会写坏分区。F7005MV3 有独立适配的 bootweb，见 [f7005mv3/NO-SERIAL.md](f7005mv3/NO-SERIAL.md)。

## 6. 串口 TTL 收不到数据

- 板子背面二维码上方 4 针焊盘才可能是 UART（F7005TV3 实测位置），正面 4 针可能是 USB2.0 预留位
- CH340/CH341 模块在 macOS 上需要 WCH 驱动，并在「系统设置 → 通用 → 登录项与扩展 → 驱动扩展」里启用
- 模块 TX↔板 RX、RX↔板 TX、GND↔GND，**VCC 不接**
- 只接 RX 扫一遍焊盘（不会损坏），能出文本的是板子 TX
- 模块自环（TX-RX 短接）能回显，说明模块链路没问题

## 7. 刷机/升级相关

| 现象 | 原因 |
| :--- | :--- |
| `wget` 在 ZWRT 里 `Operation not permitted` | ujail 沙箱限制；改用 `ssh root@… 'cat > /tmp/f'` 推文件 |
| busybox tftp 上传卡住 | 服务端从临时端口回 ACK，busybox 只认原端口；用 `tools/tftp_recv2.py`（同端口应答） |
| tftp 传到一半断 | 关闭 telnet 会话时子进程被杀；保持会话或 `nohup` |
| `/tmp` 写不下大分区 | 原厂 `/tmp` 只有 35 MB tmpfs；gzip 或分块 |
| `go-bootstrap cannot be installed on linux/arm64` | 换预编译二进制（v4 起已移除 nikki/mihomo/yq，不再涉及） |
| `zlib` 004/005 补丁 `Hunk FAILED` | 上游 zlib 1.3.1→1.3.2 后旧补丁残留；新版上游已删整套 zlib 补丁 → 删除残留旧文件 |
| `dropbear` 旧补丁 0001–0008 失败 | dropbear 2026.95 已删除这些补丁 → 删除残留旧文件 |
| `rust [host]` 编译极慢/卡在下载 | ruby YJIT 依赖 rust；关 `CONFIG_RUBY_ENABLE_YJIT` |
| 同名大文件反复下载失败 | curl 垫片 `--max-time` 太短；用 `/usr/bin/curl` 手工下到 `dl/` 并核对 hash |
| 两个 `make -j8` 同时跑 | 失败后旧进程树未退；杀干净旧树后重跑 |
| `tmp` / 权限错误 | 清理 `tmp` 后 `/build` 所有者变化；`chown -R builder:builder /build` |
| `.apk ... version is invalid`（`~unknown`） | 没有 `.git`，放 `version` 文件 |
| `u-boot` 分区 Permission denied（ZWRT 内） | DTS 标了只读；用补丁重编译 |

## 8. `sysupgrade` 后 UBI 只有 `kernel` + `rootfs_data`，内核 panic

### 现象（实测 SN `3384494CBCDF262F6`）

- 串口日志：Linux 7.3.10 能启动，UBI 也能 attach，但始终没有 `ubiblock` 创建消息，随后：
  `VFS: Cannot open root device "" or unknown-block(0,0)` → `Kernel panic - not syncing: VFS: Unable to mount root fs`
- 在 RAM initramfs 里执行 `ubinfo -a`，只有两个卷：
  - `kernel`：192 LEBs / 24,379,392 B，内容是 24,259,668 B 的 v4.1 `initramfs.itb` FIT（`kernel-1` + `initrd-1` + `fdt-1`）
  - `rootfs_data`：1645 LEBs，空
  - **没有 `rootfs` 卷**。内核 `265-mtd-ubi-auto-rootfs-ubiblock.patch` 只对名字叫 `rootfs` 的卷创建 ubiblock，所以 `ROOT_DEV` 一直是 0。

这不是 7.3.10 内核回归；v4.1 内核本身没有问题。

### 根因

- 当时升级的是 `…-initramfs.itb`（原始 FIT），不是 `…-sysupgrade.bin`（tar）。
- `nand_do_flash_file()` 会识别 `fit` 并调用 `nand_upgrade_fit()`：把 FIT 写进 UBI 的 `kernel` 卷，同时不写 `root`，于是原来的 `rootfs` 被删除，UBI 只剩 `kernel` + `rootfs_data`。
- v4.1 及更早版本的 `platform_check_image()` 在 raw-kernel + UBI 布局下调用 `nand_do_platform_check()`，而后者接受 `fit` 类型；所以 `sysupgrade -T initramfs.itb` 甚至会返回成功。
- v4.2 已在 `platform_check_image()` 和 `platform_do_upgrade()` 里用 `zte_refuse_raw_fit()` 拒绝原始 FIT/initramfs，并提示必须使用完整 sysupgrade 包。

### 恢复步骤

1. TTL 进 U-Boot，TFTP 引导 RAM initramfs（15.5 MB 的 `i2.itb`，或当前 v4.9 的 `initramfs.itb`）：

   ```
   tftpboot 0x88000000 i2.itb
   bootm 0x88000000#config-1
   ```

   TFTP 服务端配置见 `docs/FLASH-TTL.md`。如果已经能从 ssh 进入内存系统，直接跳过这一步。

2. 在 RAM 系统里确认 UBI 卷名：

   ```
   ubinfo -a | grep -E "Name:|Volumes count"
   ```

   若只有 `kernel` 和 `rootfs_data`，且 `kernel` 卷里是 FIT（`dd if=/dev/ubi0_0 bs=4 count=1 | hexdump -C` 看到 `d00dfeed`），就是本问题。

3. 重建 UBI，并刷**正式** sysupgrade 包：

   ```
   # 先把 …-v4.9-sysupgrade.bin 放到 /tmp；不要放 initramfs.itb
   ubidetach -m 4 2>/dev/null
   ubiformat /dev/mtd4 -y
   sysupgrade -n /tmp/zwrt-f7015tv3-openclash-myos-v4.9-sysupgrade.bin
   ```

   不需要手动建 UBI 卷；`sysupgrade` 会把 kernel 写入 mtd3，并创建 `rootfs` + `rootfs_data`。

4. 重启后正常日志应包含：

   ```
   block ubiblock0_0: created from ubi0:0(rootfs)
   ubiblock: device ubiblock0_0 (rootfs) set to be root filesystem
   ```

5. 错误的 sysupgrade 已经删除了原来的 `rootfs_data`，所以网络、PPPoE、OpenClash 等用户配置不会自动恢复；出厂 SN/MAC/LOID 在 `parameter tags` 分区（mtd2）里，未受影响。恢复后需要重新配置，或从自己的配置备份中恢复。

### 以后怎么刷

- 正式固件只用 `…-sysupgrade.bin`；`…-initramfs.itb` 只用于 TFTP/U-Boot 引导到内存，**绝不能**用 LuCI / `sysupgrade` 刷写。
- v4.2 起固件会在升级校验阶段拒绝 raw FIT；v4.1 及更早版本没有这层保护，建议先升级到最新版本（当前 v4.9）。

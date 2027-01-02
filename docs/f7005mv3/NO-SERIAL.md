# ZTE F7005MV3 原厂固件免拆刷机（webFac 80 端口 → 临时 telnet → bootweb/内存版 → sysupgrade）

> 适用：**原厂** ZTE ZXHN F7005MV3（中国移动，`vid=5`，256 MiB SPI-NAND）。
> 本文流程已在 2027-01-02 于两台原厂 F7005MV3 上实机走通，原厂版本 **`V2.3.0P1T11` / U-Boot `V2.0.0P1N19`**。
> 全程不需要 TTL、不需要 TFTP，也不需要拆机；但需要写入原厂 U-Boot 环境和 Flash 分区，务必先完成完整备份并准备 TTL 兜底。
> 如果原厂版本封堵了 webFac / 临时 telnet，或设备已经是旧 `8M + 145M` 布局的 ZWRT，请改用 [FLASH-TTL.md](FLASH-TTL.md)。

---

## 0. 流程概览

1. 原厂 Web（`CMCCAdmin` + 超级管理员密码）确认型号、SN、软件/BOOT 版本。
2. 用 `zteOnu` 在 **80 端口**打开临时 telnet（中国移动版 webFac；8080 端口实测返回 `no_cmd_match`）。
3. 通过临时 telnet root **先备份原厂全部分区**到电脑上 SN 命名的文件夹。
4. 把 bootweb 写到原厂 `others` 尾部、initramfs 写到空闲的 40 MiB kernel 槽。
5. 派生并写入新的 U-Boot 环境变量（bootcmd 先试 bootweb → 最终 kernel → initramfs → `zxboot`）。
6. 重启进入内存版 ZWRT；上传正式 sysupgrade，`ubiformat` 后 `sysupgrade -n`，重启进入正式 ZWRT。
7. 在正式系统中设置 root 密码；之后 bootweb 可用于网页救砖。

原厂系统和 ZWRT 的 U-Boot 环境都使用这台设备自己的原厂数据（`bootargs`、`ethaddr`、`mtdids` 等）派生，不要套用其他机型的 env 文件。

---

## 1. 原厂分区与启动槽

实测原厂 `/proc/mtd`（`V2.3.0P1T11`）：

| MTD | 名字 | 大小 | 起始偏移 | 说明 |
| :--- | :--- | ---: | ---: | :--- |
| mtd0 | whole flash | 256 MiB | 0x0 | 整片视图 |
| mtd1 | u-boot | 3 MiB | 0x0 | U-Boot；环境变量在内部偏移 `0x280000` |
| mtd2 | others | 2 MiB | 0x300000 | 前部为原厂启动数据，尾部 256 KiB 可放 bootweb |
| mtd3 | parameter tags | 2 MiB | 0x500000 | 出厂 SN/MAC/LOID/光校准，**绝对不写** |
| mtd4 | wlan | 2 MiB | 0x700000 | 只读数据 |
| mtd5 | usercfg | 8 MiB | 0x900000 | 只读数据 |
| mtd6 | middle | 6 MiB | 0x1100000 | 只读数据 |
| mtd7 | kernel1 | 40 MiB | 0x1700000 | 原厂内核槽 1 |
| mtd8 | kernel2 | 40 MiB | 0x3f00000 | 原厂内核槽 2 |
| mtd9 | osgi1 | 50 MiB | 0x6700000 | 原厂数据 |
| mtd10 | osgi2 | 50 MiB | 0x9900000 | 原厂数据 |
| mtd11 | plugin_data | 53 MiB | 0xcb00000 | 原厂数据 |
| mtd12 | rootfs1 | 0x22c0000 | — | 当前使用的 rootfs1 视图 |
| mtd13 | rootfs2 | 40 MiB | 0x3f00000 | rootfs2 视图（与 kernel2 重叠） |

**先判断当前从哪个槽启动**：

```sh
cat /proc/cmdline
```

- 实测设备为 `root=/dev/mtdblock12`，即当前使用 **rootfs1**，此时空闲的是 **kernel2（mtd8，绝对偏移 `0x3F00000`）**。
- 如果显示 `root=/dev/mtdblock13`（rootfs2），空闲的是 **kernel1（mtd7，绝对偏移 `0x1700000`）**；本文的 initramfs 写入位置和 `bootcmd` 中 initramfs 的读取地址都要相应改为 `mtd7` / `0x1700000`。
- 本文其余部分的示例都按实测的 rootfs1 当前槽来写。

原厂 U-Boot 环境（从 `mtd1` 备份的 `0x280000` 处取 128 KiB）中：

```text
bootcmd=zxboot
bootargs=console=ttyAMA0,115200n8 ... root=/dev/mtdblock12 ro rootfstype=jffs2 mem=512M;
...

mtdparts=mtdparts=spi-nand0:256m@0x0(whole flash),3m@0x0(u-boot),2m@0x300000(others),
          2m@0x500000(parameter tags),2m@0x700000(wlan),8m@0x900000(usercfg),
          6m@0x1100000(middle),40m@0x1700000(kernel1),40m@0x3f00000(kernel2),
          50m@0x6700000(osgi1),50m@0x9900000(osgi2),53m@0xcb00000(plugin_data),
          40m@0x1700000(rootfs1),40m@0x3f00000(rootfs2)
```

- 原厂 `zxboot` 会走签名校验，不能直接引导未签名的 ZWRT 内核；必须临时改 `bootcmd`。
- ZWRT 的 zte 目标启用了 `CONFIG_CMDLINE_FORCE=y`，并且有 UBI `rootfs` 自动设为根设备的补丁；因此原厂 `bootargs` 可以保留，不需要改（实测如此）。

---

## 2. 用 webFac 打开临时 telnet

准备电脑与光猫同一二层：网线直连 F7005MV3 的千兆 LAN 口（建议 lan2 / lan3 / lan4；2.5G lan1 在刷机流程里可能闪断）。如果电脑上还有其他网卡也在 `192.168.1.0/24`，请让到 `192.168.1.1` 的路由走直连网卡，避免误连到别的设备。

使用 [Septrum101/zteOnu](https://github.com/Septrum101/zteOnu)：

```sh
git clone https://github.com/Septrum101/zteOnu.git
cd zteOnu
go build -o zteonu .

# 中国移动版：webFac 在 80 端口
./zteonu -i 192.168.1.1 --port 80 --iface <直连光猫的网卡> \
  -u CMCCAdmin -p '<原厂 Web 超级管理员密码>'
```

- 原厂 Web 的超级管理员账号是 `CMCCAdmin`，常见默认密码为 `aDm8H%MdA`（以设备标签/实际修改后的密码为准）。
- 成功时最后会打印 `temp user: ... pass: ...` 和 `telnet verified, temp factory telnet is open`。
- **临时 telnet 账号会过期**（实测一段时间后登录会 `Access denied`）；过期就重新运行 `zteonu` 获取新账号，不需要重启设备。
- zteOnu 默认使用 8080 端口；在 F7005MV3 中国移动版上 8080 实测返回 `no_cmd_match`，**必须显式加 `--port 80`**。
- 如果端口 80 的 webFac 也无法进入工厂模式，该原厂版本可能已封堵此路径，只能改走 TTL。

拿到临时账号后，telnet 登录 F7005MV3，确认是 root shell：

```sh
telnet 192.168.1.1      # 输入 zteOnu 打印的临时用户/密码
id                      # uid=0(root)
```

---

## 3. 先做全分区备份（必做）

原厂 `/tmp` 只有约 15 MiB，但 `/upgtempfile` 有约 100 MiB，临时分区镜像放 `/upgtempfile`。原厂有 `dd`、`md5sum`、`curl`。

### 3.1 主机端接收文件

下面的最小 HTTP PUT 接收器把设备上传的文件保存到电脑当前目录的 `partitions/`（本次实机使用的是等价的接收服务；也可用现成的备份工具，关键是要在电脑上校验文件大小与 MD5）：

```python
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

out = 'partitions'
os.makedirs(out, exist_ok=True)

class H(BaseHTTPRequestHandler):
    def do_PUT(self):
        name = os.path.basename(self.path.split('?', 1)[0].lstrip('/')) or 'unnamed'
        n = int(self.headers.get('Content-Length', '0'))
        with open(os.path.join(out, name), 'wb') as f:
            while n > 0:
                b = self.rfile.read(min(1 << 20, n))
                if not b:
                    break
                f.write(b)
                n -= len(b)
        self.send_response(200)
        self.send_header('Content-Length', '2')
        self.end_headers()
        self.wfile.write(b'OK')

ThreadingHTTPServer(('0.0.0.0', 8000), H).serve_forever()
```

电脑地址假设为 `192.168.1.100`（直连光猫时的常见地址；以实际为准）。

### 3.2 设备侧逐分区读取上传

在临时 telnet 里执行（示例，建议放进 SN 命名的新目录；`SN` 可用设备的“设备标识号”，例如 `XXXXXX-ZTEG...`）：

```sh
# 设备端：先打开一个可写临时目录
mkdir -p /upgtempfile
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13; do
  dd if=/dev/mtd$i of=/upgtempfile/mtd$i.bin bs=131072 2>/dev/null
  md5sum /upgtempfile/mtd$i.bin
  curl -sS --noproxy "*" -T /upgtempfile/mtd$i.bin \
    http://192.168.1.100:8000/mtd$i.bin
  md5sum /upgtempfile/mtd$i.bin
  rm -f /upgtempfile/mtd$i.bin
done
```

- 每次上传前后 MD5 应一致；在电脑上另外计算 SHA256 并核对大小。
- `mtd1`–`mtd11` 依次拼接就是完整 256 MiB Flash；`mtd0` 是整片视图，`mtd12`/`mtd13` 与 kernel1/kernel2 重叠。备份 `mtd1`–`mtd13` 最省心。
- 至少也必须要备份：`mtd1`（u-boot 与环境变量）、`mtd2`（others）、`mtd3`（parameter tags）以及 `mtd12`/`mtd13` 或完整的 mtd1–mtd11。**没有备份不要继续**。
- 把备份放在电脑上的新文件夹里，例如 `backups/<SN>/partitions/`，并写入 `SHA256SUMS.txt`；里面有 MAC/SN/密钥，不要公开上传。

也可以把设备上的文件直接拉到电脑，或用现成的 F7005MV3 备份工具；本流程在设备端使用的是 `curl -T`，因此只需电脑端有能接收 HTTP PUT 的服务即可。

### 3.3 原厂环境变量留档

从 `mtd1.bin` 里取出 128 KiB 环境块（u-boot 内偏移 `0x280000`）：

```sh
# 电脑上或设备上均可；也可以直接从 mtd1 备份切片
dd if=partitions/mtd1.bin of=env.orig.bin bs=131072 skip=20 count=1
```

- `env.orig.bin` 结构：`4 字节 CRC32（小端） + key=value\0... + \0\0 + 0x00 填充到 0x20000`。
- CRC32 覆盖第 4 字节到结尾的整个 0x1FFFC 数据区（包含填充）。原厂 `bootcmd=zxboot`。
- 保存一份解析后的环境文本；出现问题时这是回退依据。

---

## 4. 准备 ZWRT 镜像和工具

从本仓库 v4.9 Release 下载：

| 文件 | 用途 | SHA256 |
| :--- | :--- | :--- |
| `zwrt-f7005mv3-openclash-myos-v4.9-initramfs.itb` | 临时内存版，24,773,780 bytes | `f6cebc67f16c45853b47b18b0264346deaa621625e45921f6256cd0341080497` |
| `zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin` | 正式包，27,248,923 bytes | `80fbb519936ddbca7ea6f0c9b684df160709b7d5549b9ae7e215194d19748017` |

- initramfs 需要按 128 KiB 对齐（尾部 0xFF 填充到 **0x17c0000**，即 24,903,680 bytes）；实测对齐后 MD5 `da50e00c3076ac306fc619423e618972`。
- **initramfs 不能作为 sysupgrade 包刷写**；它只用于临时引导进内存。
- 下面示例需要 NAND 擦写/回读工具。本流程实机使用的是 [jn7163/ZWRT-F7005MV3](https://github.com/jn7163/ZWRT-F7005MV3) 工具包里的 `mtd_flash_aarch64`（静态 aarch64，命令 `mtd_flash write <mtd_dev> <hex_offset> <file>`，写入前做坏块预扫描并逐块回读校验；SHA256 `2333c9b370c9c6b2e2c75696b6b9d9d196b1389d5fc14814cf85fe2f1ccc4867`）。需要先把工具上传到原厂系统的 `/tmp/mtd_flash` 并 `chmod +x`。
- 可选：bootweb `bootweb-f7005.img`（136,384 bytes；SHA256 `400315cb7daaadb7d9d4fb429f7829a208fa9a0bdca76f23a479f85b0a76db07`）写到原厂 `others` 尾部，用作网页救砖。**安装前必须确认 U-Boot 指纹是 N19/N22 且 others 尾部是干净的 0xFF**（见第 5 节）。

可以用电脑上的 HTTP 服务（例如 `python3 -m http.server 8001 --directory <目录>`）让原厂系统的 `curl` 下载这些文件；原厂系统 `/upgtempfile` 足够放 initramfs 和 bootweb。

---

## 5. 写入 bootweb / initramfs / 新 U-Boot env

### 5.1 bootweb（可选，但推荐；必须在原厂系统阶段做）

标准槽位：**others 分区尾部**，`/dev/mtd2` 内偏移 `0x1C0000`，即绝对 Flash **`0x4C0000`**，长度 256 KiB。原厂 Flash 中 `others` 前部是启动元数据，不要动头部；只写尾部。

检查：

```sh
cat /proc/mtd | grep -E "u-boot|others|parameter"
```

在电脑上检查备份的 `partitions/mtd2.bin` 的 `[0x1C0000:0x200000]` 是否全为 `0xFF`（例如 `tail -c 262144 partitions/mtd2.bin | od -An -tx1 | sort -u`）。实测尾部全为 `0xFF` 才继续；`others` 头部（前 4 KiB 等原厂元数据）不要动。

- 对实测设备，尾部全部为 `0xFF` 才继续。如果不是，先停下来确认当前 `others` 的用途。
- 从 `mtd1.bin` 备份计算 U-Boot 指纹（前 131,072 bytes 的 SHA256）：实测 N19 为 `becab8d8baae720bfd80600863f9272bf2431632aa5245935bc27df861539ae0`；jn7163 工具包还支持 N22（`8b8a9c40...`，见其脚本）。指纹不在支持列表就不要写 bootweb。
- 填充 bootweb 到 `0x40000`（尾部 0xFF）；实测 MD5 `bd085176595b484f0e877e436bb478c1`。

写入并核对（在临时 telnet root 内）：

```sh
/tmp/mtd_flash write /dev/mtd2 0x1c0000 /upgtempfile/bootweb.img
dd if=/dev/mtd2 bs=131072 skip=14 count=2 2>/dev/null | md5sum
```

- 不要在已刷成 ZWRT 的系统里尝试这一步：ZWRT 的 DTS 把 `others` 标记为只读，`/dev/mtd1` 打开写入会 `Permission denied`。bootweb 应在原厂阶段装好。
- 如果你的原厂系统已经运行过一些会改写 `others` 的操作，先核实尾部状态。

### 5.2 initramfs 写进空闲 kernel 槽

实测设备当前从 rootfs1 启动，所以写入空闲的 **mtd8（kernel2）**：

```sh
/tmp/mtd_flash write /dev/mtd8 0x0 /upgtempfile/initramfs.itb
dd if=/dev/mtd8 bs=131072 count=190 2>/dev/null | md5sum
```

- 预期回读 MD5 `da50e00c3076ac306fc619423e618972`。
- 如果 `cat /proc/cmdline` 显示从 rootfs2（`root=/dev/mtdblock13`）启动，请改为写入 mtd7（kernel1）偏移 0，并把后续 bootcmd 中 initramfs 的 `0x3f00000` 改为 `0x1700000`（同时调整 initramfs 长度保持不变）。
- 这个 40 MiB 原厂槽只是**临时**放 initramfs；正式 sysupgrade 会把 `0x1700000` 起的 233 MiB 区域格式化成 UBI，因此正式系统启动后原厂 kernel 槽会被回收。

### 5.3 新的 U-Boot 环境变量

从原厂 `env.orig.bin` 派生（保留其他变量），仅修改/增加：

```text
bootcmd=nand read 0x93000000 0x4c0000 0x40000; bootm 0x93000000; nand read 0x88000000 0x700000 0x1000000; bootm 0x88000000#config-1; nand read 0x88000000 0x3f00000 0x17c0000; bootm 0x88000000#config-1; zxboot
bootweb=nand read 0x93000000 0x4c0000 0x40000; bootm 0x93000000 serve
initrd_high=0x8f800000
mtdparts=mtdparts=spi-nand0:3m@0x0(u-boot),2m@0x300000(others),2m@0x500000(parameter tags),16m@0x700000(kernel),233m@0x1700000(ubi)
```

- **原厂 `bootargs` 保持不变**；ZWRT 内核使用 `CONFIG_CMDLINE_FORCE=y`，并会在 `rootfs` UBI 卷出现时自动设置根设备。
- `bootcmd` 的语义：
  1. 从 `others` 尾部（绝对 Flash `0x4C0000`）读 256 KiB 到 `0x93000000` 并启动 bootweb。没有按 Reset 时 bootweb 等待约 3 秒后返回，继续下一段；按住 Reset 则进入网页恢复模式。
  2. 尝试把最终 kernel 槽（`0x700000`，16 MiB）当 FIT 启动。**在 sysupgrade 之前**这里还是原厂 `wlan/usercfg/middle` 数据，不是有效 FIT，启动会失败并继续；sysupgrade 之后这里就是 ZWRT 内核。
  3. 从空闲原厂槽 `0x3F00000` 读 0x17C0000 字节的 initramfs，启动进内存版。
  4. 最后的 `zxboot` 是兜底；在正式 sysupgrade 之后原厂系统已被覆盖，不能再回到原厂。
- **不安装 bootweb**：删掉 bootcmd 开头的 `nand read 0x93000000 0x4c0000 0x40000; bootm 0x93000000; `，并不要写 `bootweb` 变量；其余不变。但这样就没有网页救砖入口。
- U-Boot env 块结构：`4 字节 CRC32（小端） + 排序后的 key=value（NUL 分隔） + 额外 NUL + 0x00 填充到 0x20000`；CRC32 覆盖整个 0x1FFFC 数据区（含填充）。从原厂 env 构造新块后，必须核对 CRC 和回读 MD5。实测本仓库流程生成的 env 块 MD5 为 `260138641277048b787319224db56709`（其他设备若原厂 env 不同，结果也会不同；以自己回读为准）。
- 写回 u-boot 分区的 `0x280000`（原厂 mtd1）：

```sh
/tmp/mtd_flash write /dev/mtd1 0x280000 /upgtempfile/env.bin
dd if=/dev/mtd1 bs=131072 skip=20 count=1 2>/dev/null | md5sum
```

- 只有确认 CRC、回读 MD5、initramfs 回读 MD5 与 bootweb 回读 MD5 全部正确后再重启。写错 env 可能导致无法启动，需要 TTL 救砖。

---

## 6. 重启、进入内存版并刷 sysupgrade

```sh
sync
reboot
```

- 没有按 Reset 时：bootweb 等约 3 秒后返回 → 最终 kernel 槽当前无效 → 从 `0x3F00000` 加载 initramfs → 进入 ZWRT 25.12 内存版。
- 实测从重启到内存版 SSH 可用约 48 秒（具体时间随设备状态变化）。
- 内存版的 IP 是 `192.168.1.1`，SSH 端口 22。v4.9 的 initramfs 中 root 密码为空；实测 Dropbear 对空密码 hash 会接受任意密码，**临时系统不要暴露在不可信网络**，刷完后立刻在正式系统中设置强密码。
- 登录后先确认：

```sh
cat /tmp/sysinfo/board_name     # zte,f7005mv3
cat /proc/mtd                   # u-boot/others/parameter tags/kernel/ubi
grep '"ubi"' /proc/mtd          # mtd4
```

把 sysupgrade 文件上传到内存版 `/tmp/sysupgrade.bin`（约 27 MB；`/tmp` 是 tmpfs，空间足够），核对 SHA256 后执行：

```sh
sha256sum /tmp/sysupgrade.bin
# 应为 80fbb519936ddbca7ea6f0c9b684df160709b7d5549b9ae7e215194d19748017
ubidetach -m 4 2>/dev/null || true
ubiformat /dev/mtd4 -y
sysupgrade -n /tmp/sysupgrade.bin
```

- 这是**不可逆**步骤：会格式化 `0x1700000` 起 233 MiB 的 UBI 区域，把原厂 kernel1/kernel2/osgi/osgi2/plugin_data 等全部回收；原厂系统只能靠备份 + TTL 恢复。
- 实测重启到正式 ZWRT 的 SSH 可用约 1 分钟。bootweb 在 `others` 尾部，不在 UBI 区域，重启后仍在。
- 进入正式 ZWRT 后，设置 root 密码：

```sh
ssh root@192.168.1.1        # 初始为空密码；尽快设置
passwd root
```

---

## 7. 验证

在正式 ZWRT 中：

```sh
cat /tmp/sysinfo/board_name     # zte,f7005mv3
cat /proc/mtd                   # mtd0 u-boot 3M / mtd1 others 2M / mtd2 parameter tags 2M / mtd3 kernel 16M / mtd4 ubi 233M
cat /etc/openwrt_release       # DISTRIB_ID='ZWRT' / 25.12-SNAPSHOT
df -h /overlay                  # /dev/ubi0_1
# bootweb 回读（others 尾部）
dd if=/dev/mtd1 bs=131072 skip=14 count=2 2>/dev/null | md5sum
# 应为 bd085176595b484f0e877e436bb478c1（如果安装了 bootweb）
# 新 U-Boot env 回读
dd if=/dev/mtd0 bs=131072 skip=20 count=1 2>/dev/null | md5sum
# 应为 260138641277048b787319224db56709（以自己写入文件为准）
```

另外检查 LuCI 登录、OpenClash、MYOS 主题和区县天气数据。刷机时若未接光纤，`pon` 会显示 `NO-CARRIER`，插回后在 LuCI 中配置 PON/LOID 与 WAN。

---

## 8. bootweb 网页救砖的使用

安装 bootweb 后，在光猫**上电阶段**检测 Reset：

1. 电脑直连光猫千兆口，网卡设为静态 `192.168.9.2 / 255.255.255.0`。
2. 光猫断电，重新上电时按住 Reset 约 **3~4 秒**后松开。
3. 浏览器打开 `http://192.168.9.1`。
4. 上传 `zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin`，按页面提示刷入并等待重启。

> 本次实机验证的是 bootweb 写入、回读、未按 Reset 时的正常启动链路，以及正式 ZWRT 正常运行；**按住 Reset 进入网页恢复页面这一步需要物理按键，未在本次验证中实际进入**。请自行在可接受风险下测试。恢复后把电脑网卡改回 DHCP 或原来的 `192.168.1.100`，再访问 `http://192.168.1.1`。

---

## 9. 已知坑 / 红线

- **8080 ≠ 80**：F7005MV3 中国移动版 webFac 在 80 端口；用 8080 会返回 `no_cmd_match`，无法进入工厂模式。
- 临时 telnet 账号会过期；失效就重跑 zteOnu，不需要重启设备。不要把这些账号写进公开脚本/仓库。
- `webFac` 依赖同一二层和正确的客户端 MAC；如果电脑同时连着其他 `192.168.1.0/24` 网络，确认 `192.168.1.1` 的 ARP/路由指向直连网卡，避免连到别的光猫。
- **先备份再写入**：至少 mtd1–mtd11；原厂环境块和 bootweb 槽状态都要留档。原厂 `/tmp` 约 15 MiB，大文件放 `/upgtempfile`。
- **不要写 `parameter tags`、`wlan`、`usercfg`、`middle`**；本流程只写 u-boot env、others 尾部、空闲 kernel 槽。
- **bootweb 必须在原厂阶段写入 `others` 尾部**；ZWRT 下 `others` 是只读的。若已经刷成 ZWRT 才想补装 bootweb，可参考附录的非标准做法，但更推荐在下次刷回原厂/TTL 时按标准位置安装，或重新编译去掉 `others` 只读的固件。
- initramfs 不能当 sysupgrade 包使用；正式系统只能用 `…-sysupgrade.bin`。
- **F7005MV3 的偏移不要套用到 F7015TV3 / F7615UV3b**：F7005 的 `kernel1/kernel2` 各 40 MiB、`others` 尾部 `0x4C0000`、U-Boot env `0x280000`；其他机型的 layout 不同。
- 原厂免拆流程依赖 webFac；部分原厂版本可能关闭该能力。遇到 `zteonu` 无法进入工厂模式时，直接改用 [FLASH-TTL.md](FLASH-TTL.md)。
- 正式刷完后 `zxboot` 已不能回原厂系统；回退原厂需要 TTL + 恢复完整 mtd1–mtd11 备份 + 原厂 env。

---

## 附录：已经刷成 ZWRT 后再补 bootweb（非标准，实测过）

在 ZWRT 下 `others` 只读，写 `/dev/mtd1` 的 `0x1C0000` 会返回 `open mtd: Permission denied`。另一种可行但不标准的做法是利用可写的 **kernel 分区尾部**（不要覆盖内核 FIT）：

- 在 kernel 分区（`/dev/mtd3`，16 MiB）内找一段干净、未被内核 FIT 使用的 256 KiB 区域；实测放在偏移 **`0xF00000`**（绝对 Flash `0x1600000`），bootweb 写入后回读 MD5 为 `bd085176595b484f0e877e436bb478c1`。
- U-Boot `bootcmd` 开头改为 `nand read 0x93000000 0x1600000 0x40000; bootm 0x93000000; ...`，`bootweb` 变量也使用 `0x1600000` 的 serve 命令。
- 这种方案 bootweb 位于 kernel 分区尾部，未来 sysupgrade 若重写/扩大 kernel 分区可能把它覆盖；覆盖后 `bootm` 失败会继续尝试下一段，正常启动通常不受影响，但 bootweb 需要重新安装。标准做法仍然是第 5 节的原厂 `others` 尾部安装。

---

## 参考

- [Septrum101/zteOnu](https://github.com/Septrum101/zteOnu) — webFac 临时 telnet 工具
- [jn7163/ZWRT-F7005MV3](https://github.com/jn7163/ZWRT-F7005MV3) — F7005MV3 免拆备份/刷机工具包（bootweb-f7005.img、mtd_flash_aarch64 的来源）
- [Nattsu39/zte133-flash](https://github.com/Nattsu39/zte133-flash) — F7005MV3 bootweb、5 分区布局与免拆方案研究
- 本仓库 TTL 兜底流程：[FLASH-TTL.md](FLASH-TTL.md)

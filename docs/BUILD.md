# 编译说明

本仓库不包含完整的 OpenWrt 源码树，只包含「相对上游的改动 + 完整 .config + 自制工具」。
按下面步骤即可复现。

## 环境

- Linux x86_64 或 **aarch64** 主机（macOS 用 Docker/Colima 起一个 linux/arm64 的 Debian 即可）
- 约 40 GB 磁盘、8 GB 内存、8 核
- 依赖见 [ZWRT README](https://github.com/fxfall/ZWRT)（Debian bookworm 列表；arm64 主机可省略 multilib）

## 步骤

```bash
# 1. 上游源码（分支 next）
git clone --depth 1 -b next https://github.com/fxfall/ZWRT.git
cd ZWRT

# 2. feeds
./scripts/feeds update -a && ./scripts/feeds install -a

# 3. 加入包
#    主题（从 an7581 仓库取 luci-theme-myos-new）
git clone --depth 1 https://github.com/zxl8888888888/an7581-HG5585-md-mf.git /tmp/myos
mkdir -p package/myos && cp -r /tmp/myos/package/luci-theme-myos-new package/myos/

#    nikki（只要 luci-app-nikki 和 nikki 两个源码包；mihomo/yq 用预编译包替代）
git clone --depth 1 https://github.com/nikkinikki-org/OpenWrt-nikki.git /tmp/nikki
mkdir -p package/nikki
cp -r /tmp/nikki/nikki /tmp/nikki/luci-app-nikki package/nikki/

# 4. 打补丁
#    a) u-boot 分区可写（否则内存版里改不了 env）
patch -p1 < patches/0001-f7015tv3-u-boot-writable.patch
#    b) 首次启动开 DHCP / 默认切 MYOS 主题（注意排序要在 99-zx279133-theme 之后）
install -m755 patches/uci-defaults/99-zte-onu-dhcp \
      target/linux/zte/base-files/etc/uci-defaults/
install -m755 patches/uci-defaults/99-zz-myos-theme \
      target/linux/zte/base-files/etc/uci-defaults/
#    c) nikki 的 yq 依赖改成 yq-prebuilt
(cd package/nikki/nikki && patch -p1 < ../../../patches/nikki/0001-use-prebuilt-yq.patch)

# 5. 预编译包（mihomo / yq）
mkdir -p package/nikki/mihomo-meta/files package/nikki/yq-prebuilt/files
cp patches/packages/mihomo-meta.Makefile package/nikki/mihomo-meta/Makefile
cp patches/packages/yq-prebuilt.Makefile package/nikki/yq-prebuilt/Makefile
#    二进制用 Go 交叉编译（见下一节），放到各自 files/ 下，文件名 mihomo / yq
cp /path/to/mihomo package/nikki/mihomo-meta/files/mihomo
cp /path/to/yq     package/nikki/yq-prebuilt/files/yq
chmod 755 package/nikki/mihomo-meta/files/mihomo package/nikki/yq-prebuilt/files/yq

# 6. 配置
cp config/zwrt-f7015tv3-nikki-myos.config .config
printf '1\n' > version          # 见「已知坑」：没有 .git 时版本号会变成 ~unknown，apk 拒绝
make defconfig

# 7. 编译
make download -j8
make -j8
```

产物在 `bin/targets/zte/zx279133/`：
`zwrt-zte-zx279133-zte_f7015tv3-initramfs.itb` 与
`zwrt-zte-zx279133-zte_f7015tv3-squashfs-sysupgrade.bin`。

## 预编译 mihomo / yq

OpenWrt 的 `golang-bootstrap` **不支持 arm64 宿主机**
（`go-bootstrap cannot be installed on linux/arm64`），所以这两个 Go 包改成
「在别处编好，作为二进制包安装」。版本与上游一致：

```bash
# mihomo v1.19.35（需要 Go 1.23 左右；本仓库用 GOTOOLCHAIN 自动切换）
git clone --depth 1 --branch v1.19.35 https://github.com/MetaCubeX/mihomo.git
cd mihomo && GOTOOLCHAIN=go1.23.12 GOOS=linux GOARCH=arm64 CGO_ENABLED=0 \
  go build -tags with_gvisor -trimpath \
  -ldflags "-s -w -X github.com/metacubex/mihomo/constant.Version=v1.19.35" \
  -o mihomo .

# yq v4.54.1（需要 Go >= 1.26）
git clone --depth 1 --branch v4.54.1 https://github.com/mikefarah/yq.git
cd yq && GOOS=linux GOARCH=arm64 CGO_ENABLED=0 go build -trimpath -ldflags "-s -w" -o yq .
```

`mihomo-meta` 安装时把二进制放到 `/usr/bin/mihomo`（nikki 的 init 脚本硬编码这个路径），
同时建 `/usr/libexec/mihomo` 软链；`yq-prebuilt` 放到 `/usr/bin/yq`。

## 已知坑（都是实测踩过的）

| 现象 | 原因 | 处理 |
| :--- | :--- | :--- |
| `configure: error: you should not run configure as root` | 在容器里用 root 编译，tar 的 configure 拒绝 | 建普通用户，`chown -R` 后用它编译 |
| `apk mkpkg ... package version is invalid`（`…~unknown`） | 源码没有 `.git`，`getver.sh` 回落 `unknown`；apk 不接受 `~unknown` | 放一个 `version` 文件（内容 `1`） |
| `Could not resolve host` | 容器 DNS 失效（colima 重启后） | `printf 'nameserver 223.5.5.5\nnameserver 1.1.1.1\n' > /etc/resolv.conf` |
| 下载任务挂死不动 | 某些源（infraroot/openssl.org）零速率，curl 只有 connect-timeout | 换带 `--max-time` 的 curl 垫片，并加 `DOWNLOAD_MIRROR=https://sources.cdn.openwrt.org` |
| `defunct` 进程导致 make 卡住 | 被 kill 的子进程留下僵尸，jobserver token 泄漏 | 重启容器 |
| `go-bootstrap cannot be installed on linux/arm64` | OpenWrt Go 引导包没有 arm64 | 用预编译二进制（本仓库做法） |
| `33s`/secure boot 校验失败 | 改动了 `u-boot` 分区 | 永远不要写 `mtd0` |

## 备注

- 本仓库的 `.config` 里 u-boot 分区是可写的（`0001` 补丁）。这是为了能在内存版里改 U-Boot env；
  如果你不需要，可以去掉补丁，但那样就得回到 U-Boot 串口去改 env。
- 编译产物里 `mihomo` 有 56 MB，squashfs 压缩后 sysupgrade 约 52 MB。

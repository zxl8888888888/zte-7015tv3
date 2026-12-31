# 编译说明

本仓库不包含完整的 OpenWrt 源码树，只包含「相对上游的改动 + 完整 .config + 自制工具」。
按下面步骤即可复现 F7005MV3 的 v4.9 固件（版本号与 zte-7015tv3 同步）。

## 环境

- Linux x86_64 或 **aarch64** 主机（macOS 用 Docker/Colima 起一个 linux/arm64 的 Debian 即可）
- 约 40 GB 磁盘、8 GB 内存、8 核
- 依赖见 [ZWRT README](https://github.com/fxfall/ZWRT)（Debian bookworm 列表；arm64 主机可省略 multilib）

## 步骤

```bash
# 1. 上游源码（固定 2026-12-28 的 770b9f0c，与 zte-7015tv3 v4.9 相同基线）
git clone https://github.com/fxfall/ZWRT.git
cd ZWRT
git checkout 770b9f0ccf82e83901a3110f8c9611e4d631b44c

# 2. feeds
./scripts/feeds update -a && ./scripts/feeds install -a

# 3. 加入包
#    主题：an7581-Mos 仓库的 luci-theme-myos-new（r12，无 Wi-Fi 版）
#    注意固定到 fw-20261227-095604-37 标签：后续 an7581-Mos 的主题已升级到更新的
#    PKG_RELEASE，下面 0002/0004/0005/0008–0013/0015/0016 补丁是按 r12 制作的
git clone --depth 1 --branch fw-20261227-095604-37 \
    https://github.com/zxl8888888888/an7581-Mos.git /tmp/mos
mkdir -p package/myos && cp -r /tmp/mos/package/luci-theme-myos-new package/myos/

#    Vantage 1.5.1：主题 + Dashboard（luci-app-vantage）
git clone --depth 1 --branch v1.5.1 https://github.com/anothaDev/luci-theme-vantage.git /tmp/vantage
mkdir -p package/vantage
cp -r /tmp/vantage/luci-theme-vantage /tmp/vantage/luci-app-vantage package/vantage/

#    OpenClash：只需要 luci-app-openclash（内核运行时自行下载）
git clone --depth 1 https://github.com/vernesong/OpenClash.git /tmp/openclash
mkdir -p package/openclash && cp -r /tmp/openclash/luci-app-openclash package/openclash/

# 4. 打补丁 / 加 uci-defaults / 数据
#    a) F7005MV3 的 u-boot 分区可写（否则内存版里改不了 U-Boot env）
patch -p1 < patches/0001-f7005mv3-u-boot-writable.patch
#    b) 首次启动开 DHCP / 默认切 MYOS 主题 / 启用 UPnP / 迁移 NPU offload
#       （注意排序要在 99-zx279133-theme 之后）
install -m755 patches/uci-defaults/99-zte-onu-dhcp \
      target/linux/zte/base-files/etc/uci-defaults/
install -m755 patches/uci-defaults/20-zz-myos-theme-save \
      target/linux/zte/base-files/etc/uci-defaults/
install -m755 patches/uci-defaults/99-zz-myos-theme \
      target/linux/zte/base-files/etc/uci-defaults/
install -m755 patches/uci-defaults/99-zz-upnp-pcp \
      target/linux/zte/base-files/etc/uci-defaults/
install -m755 patches/uci-defaults/99-zz-zte-flow-offload \
      target/linux/zte/base-files/etc/uci-defaults/
#    c) 主题：无 Wi-Fi 型号（含 f7005mv3）不采集 wireless/iwinfo
(cd package/myos/luci-theme-myos-new && patch -p1 < ../../../patches/0002-myos-no-wireless.patch)
#    c2) 手动城市天气（移除 IP 自动定位）与主题列表去重（Mos + Vantage）
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0004-myos-weather-manual-city.patch && \
 patch -p1 < ../../../patches/0005-myos-theme-list-vantage.patch)
#    c3) Vantage 只注册主题，不把默认主题改成 Vantage
(cd package/vantage/luci-theme-vantage && \
 patch -p1 < ../../../patches/0006-vantage-register-without-default.patch)
#    c4) Vantage 外壳下的 MYOS 首页适配
(cd package/vantage/luci-theme-vantage && \
 patch -p1 < ../../../patches/0007-vantage-myoshome-compat.patch)
#    c5) MYOS 首页标题、品牌图、无 Wi-Fi 卡片与主题文案
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0008-myos-home-compat-details.patch)
#    c6) 把 MYOS 样式限制在内容区，弹窗移入内容区并更新缓存版本
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0009-myos-content-scope.patch)
#    c7) 修复 Mos 登录页的 .m-auth 作用域与缓存版本
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0010-myos-login-auth-scope.patch)
#    c8) Mos 侧栏不显示 Vantage 专属 Dashboard 入口
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0011-myos-hide-vantage-dashboard-menu.patch)
#    c9) Mos 主题下 /admin 与 /admin/dashboard 回到首页
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0012-myos-dashboard-route.patch)
#    c10) MYOS 首页显示 ZTE NPU 硬件加速的真实状态
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0013-myos-zte-acceleration-status.patch)
#    c11) LuCI 下拉菜单按可视窗口计算空间，底部放不下时向上展开
(cd feeds/luci/modules/luci-base && \
 patch -p1 < ../../../../patches/0014-luci-dropdown-viewport-fit.patch)
#    c12) Mos 卡片内打开下拉时抬升卡片层级，避免被后面的卡片遮挡
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0015-myos-dropdown-layer.patch)
#    c13) 天气城市改为本地行政区数据手动搜索到省/市/区县，弹窗居中
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0016-myos-weather-district.patch)
#    d) 内置 ZTE SQM 应用特征库 oaf.db（887 应用 / 1466 域名，ZOAF v2）
install -D -m644 oaf/oaf.db target/linux/zte/base-files/etc/sqm-npu/oaf.db
#    e) 拒绝把原始 FIT/initramfs 当作 sysupgrade 包
patch -p1 < patches/0003-zte-reject-raw-fit-sysupgrade.patch
#    h) 内置中国省/市/区县行政区数据（天气搜索精确到区县，MIT）
install -D -m644 weather/china_admin_divisions.json \
      target/linux/zte/base-files/etc/myos-weather/china_admin_divisions.json
install -D -m644 weather/LICENSE \
      target/linux/zte/base-files/etc/myos-weather/LICENSE
# 5. 配置
cp config/zwrt-f7005mv3-openclash-myos.config .config
printf '1\n' > version            # 避免没有 .git 时 REVISION 变成 ~unknown 被 apk 拒绝
make defconfig

# 6. 编译
make download -j8
make -j8
```

产物在 `bin/targets/zte/zx279133/`：
`zwrt-zte-zx279133-zte_f7005mv3-initramfs.itb` 与
`zwrt-zte-zx279133-zte_f7005mv3-squashfs-sysupgrade.bin`。

发布到 GitHub Release 时重命名为（版本号跟随 zte-7015tv3，当前 v4.9）：
`zwrt-f7005mv3-openclash-myos-v4.9-sysupgrade.bin` 与 `zwrt-f7005mv3-openclash-myos-v4.9-initramfs.itb`。

## 配置要点（v4.9）

- `CONFIG_TARGET_zte_zx279133_DEVICE_zte_f7005mv3=y`（`CONFIG_TARGET_PROFILE="DEVICE_zte_f7005mv3"`）
- 版本标识与 zte-7015tv3 v4.9 一致：不修改 `include/version.mk`，固件内显示上游默认 `ZWRT 25.12-SNAPSHOT 1`；
  v4.9 只用于 Release 标签与固件文件名（`version` 文件必须保持数字 `1`，因为 apk 要求 `base-files` 包版本 `日期.随机~REVISION` 的 `~` 后必须是数字）
- `CONFIG_PACKAGE_luci-theme-myos-new=y`（r12 无 Wi-Fi 主题 + no-wireless 补丁，含 `f7005mv3`）
- `CONFIG_PACKAGE_luci-theme-vantage=y`、`CONFIG_PACKAGE_luci-app-vantage=y`（Vantage 1.5.1，主题 + Dashboard）
- `CONFIG_PACKAGE_luci-i18n-vantage-theme-zh-cn=y`、`CONFIG_PACKAGE_luci-i18n-vantage-zh-cn=y`（Vantage 中文语言包）
- `patches/0001`：只改 F7005MV3 DTS 的 `u-boot` 分区（去掉 `read-only`），与 7015tv3 的 0001 等价；
  DTS 里其余分区（`others` / `parameter tags`）保持只读
- `patches/0002`：在 7015tv3 的机型名单（f7015tv3 / f7005tv3 / f7015uv3b）基础上加入 `f7005mv3`，
  并保留 `/sys/class/ieee80211` 兜底
- `patches/0003`：`platform_check_image` / `platform_do_upgrade` 拒绝原始 FIT/initramfs；
  对 F7005MV3 的 raw kernel + shared UBI 布局生效
- `patches/0004`–`0016`、`uci-defaults`、`weather/`、`oaf/`：与 zte-7015tv3 v4.9 完全一致，
  详见 [zte-7015tv3 docs/BUILD.md](https://github.com/zxl8888888888/zte-7015tv3/blob/main/docs/BUILD.md)
- `CONFIG_PACKAGE_luci-app-openclash=y`（会自动拉起 `ruby`、`ruby-yaml`、`dnsmasq-full`、`bash`、`curl`、`unzip` 等）
- `CONFIG_PACKAGE_miniupnpd-nftables=y` + `CONFIG_PACKAGE_luci-app-upnp=y` + `luci-i18n-upnp-zh-cn=y`
- **`# CONFIG_RUBY_ENABLE_YJIT is not set`**：ruby 默认开 YJIT 会拉入 `rust/host`（长编译），OpenClash 不需要

## 已知坑（实测踩过的）

| 现象 | 原因 | 处理 |
| :--- | :--- | :--- |
| `configure: error: you should not run configure as root` | root 编译被 tar configure 拒绝 | 建普通用户、`chown -R` 后用 builder 编译 |
| `apk mkpkg ... package version is invalid`（`…~unknown` 或 `…~abc`） | 源码没有 `.git` 时回落 `unknown`；`version` 写非数字时 `~` 后不合法 | `version` 文件写数字 `1`，不要注入非数字版本号 |
| `Could not resolve host` | 容器 DNS 失效（colima 重启后） | `printf 'nameserver 223.5.5.5\nnameserver 1.1.1.1\n' > /etc/resolv.conf` |
| `make download` 卡死 | 某些源零速率 | curl 加 `--max-time`/`--speed-limit`，并设 `DOWNLOAD_MIRROR=https://sources.cdn.openwrt.org` |
| 两个 `make -j8` 同时跑 | 前一次失败后的子任务还在跑 | 杀干净旧进程树再重跑 |
| `tmp` / 权限错误 | 清理 `tmp` 后 `/build` 所有者变了 | `chown -R builder:builder /build` |
| 切到 `zte_f7005mv3` 后 kernel 重新解包编译 | 目标 DTS/配置变化导致 `target/linux` 重新编译 | 正常现象，等待编译完成 |
| 版本号要不要跟着 7015tv3 改 | 本固件发布号与 zte-7015tv3 版本号同步（当前 v4.9） | 只改 Release 标签/文件名，不改固件内部默认版本 |

更多主题/Vantage/天气/OpenClash 的坑见 [zte-7015tv3 docs/BUILD.md](https://github.com/zxl8888888888/zte-7015tv3/blob/main/docs/BUILD.md)（两套固件共用同一批补丁）。

## 备注

- 本仓库的 `.config` 里 u-boot 分区是可写的（`0001` 补丁），便于在内存版里修改 U-Boot env。
- 编译产物里 `luci-app-openclash` 只有界面与脚本，**Clash 内核不在固件里**，需要首次运行时在线下载。
- `initramfs.itb` 体积大于 16 MiB kernel 槽，只能 TFTP 引导进内存；原厂首次刷机流程见 `docs/FLASH-TTL.md`。
- **不要用 `sysupgrade` 刷 `initramfs.itb`**：只能刷 `…-sysupgrade.bin`。固件会在升级校验时拒绝原始 FIT/initramfs。

# 编译说明

本仓库不包含完整的 OpenWrt 源码树，只包含「相对上游的改动 + 完整 .config + 自制工具」。
按下面步骤即可复现 **F7015TV3**、**F7005MV3** 和 **F7615UV3b** 三个型号；三个型号使用同一套源码、功能补丁和数据，各自使用对应的 `.config`、机型 DTS 补丁和发布文件名。其中 F7615UV3b 是带 MT7916 Wi-Fi 6 的机型，会额外启用无线协议栈。

## 环境

- Linux x86_64 或 **aarch64** 主机（macOS 用 Docker/Colima 起一个 linux/arm64 的 Debian 即可）
- 约 40 GB 磁盘、8 GB 内存、8 核
- 依赖见 [ZWRT README](https://github.com/fxfall/ZWRT)（Debian bookworm 列表；arm64 主机可省略 multilib）

## 步骤

```bash
# 1. 上游源码（固定 2026-12-28 的 770b9f0c；三个型号共用同一基线）
git clone https://github.com/fxfall/ZWRT.git
cd ZWRT
git checkout 770b9f0ccf82e83901a3110f8c9611e4d631b44c

# 2. feeds
./scripts/feeds update -a && ./scripts/feeds install -a

# 3. 加入包
#    主题：an7581-Mos 仓库的 luci-theme-myos-new（r12，无 Wi-Fi 版）
#    固定到 fw-20261227-095604-37 标签：0002/0004/0005/0008–0013/0015/0016 是按 r12 制作的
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
#    a) u-boot 分区可写（否则内存版里改不了 U-Boot env）
#       三个型号各有一份 DTS 补丁，三份都要应用到同一源码树
patch -p1 < patches/0001-f7015tv3-u-boot-writable.patch
patch -p1 < patches/0001-f7005mv3-u-boot-writable.patch
patch -p1 < patches/0001-f7615uv3b-u-boot-writable.patch
#    b) 首次启动开 DHCP / 默认切 MYOS 主题（注意排序要在 99-zx279133-theme 之后）
install -m755 patches/uci-defaults/99-zte-onu-dhcp \
      target/linux/zte/base-files/etc/uci-defaults/
install -m755 patches/uci-defaults/20-zz-myos-theme-save \
      target/linux/zte/base-files/etc/uci-defaults/
install -m755 patches/uci-defaults/99-zz-myos-theme \
      target/linux/zte/base-files/etc/uci-defaults/
#    c) 主题：无 Wi-Fi 型号（含 f7005mv3；不含带 Wi-Fi 的 f7615uv3b）不采集 wireless/iwinfo（模型名单 + /sys/class/ieee80211 兜底）
(cd package/myos/luci-theme-myos-new && patch -p1 < ../../../patches/0002-myos-no-wireless.patch)
#    c2) v4.3：手动城市天气（移除 IP 自动定位）与主题列表去重（Mos + Vantage）
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0004-myos-weather-manual-city.patch && \
 patch -p1 < ../../../patches/0005-myos-theme-list-vantage.patch)
#    c3) v4.3：Vantage 只注册主题，不把默认主题改成 Vantage
(cd package/vantage/luci-theme-vantage && \
 patch -p1 < ../../../patches/0006-vantage-register-without-default.patch)
#    c4) v4.4/v4.5：Vantage 外壳下的 MYOS 首页适配
(cd package/vantage/luci-theme-vantage && \
 patch -p1 < ../../../patches/0007-vantage-myoshome-compat.patch)
#    c5) v4.4：MYOS 首页标题、品牌图、无 Wi-Fi 卡片与主题文案
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0008-myos-home-compat-details.patch)
#    c6) v4.5：把 MYOS 样式限制在内容区，弹窗移入内容区并更新缓存版本
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0009-myos-content-scope.patch)
#    c7) v4.6：修复 Mos 登录页的 .m-auth 作用域与缓存版本
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0010-myos-login-auth-scope.patch)
#    c8) v4.6：Mos 侧栏不显示 Vantage 专属 Dashboard 入口
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0011-myos-hide-vantage-dashboard-menu.patch)
#    c9) v4.6：Mos 主题下 /admin 与 /admin/dashboard 回到首页
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0012-myos-dashboard-route.patch)
#    c10) v4.7：MYOS 首页显示 ZTE NPU 硬件加速的真实状态
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0013-myos-zte-acceleration-status.patch)
#    c11) v4.8：LuCI 下拉菜单按可视窗口计算空间，底部放不下时向上展开
(cd feeds/luci/modules/luci-base && \
 patch -p1 < ../../../../patches/0014-luci-dropdown-viewport-fit.patch)
#    c12) v4.8：Mos 卡片内打开下拉时抬升卡片层级，避免被后面的卡片遮挡
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0015-myos-dropdown-layer.patch)
#    c13) v4.9：天气城市改为本地行政区数据手动搜索到省/市/区县，弹窗居中
(cd package/myos/luci-theme-myos-new && \
 patch -p1 < ../../../patches/0016-myos-weather-district.patch)
#    d) 内置 ZTE SQM 应用特征库 oaf.db（887 应用 / 1466 域名，ZOAF v2）
install -D -m644 oaf/oaf.db target/linux/zte/base-files/etc/sqm-npu/oaf.db
#    e) 拒绝把原始 FIT/initramfs 当作 sysupgrade 包（v4.2 防误刷）
patch -p1 < patches/0003-zte-reject-raw-fit-sysupgrade.patch
#    f) 首次启动启用 UPnP IGD + PCP/NAT-PMP
install -m755 patches/uci-defaults/99-zz-upnp-pcp \
      target/linux/zte/base-files/etc/uci-defaults/
#    g) v4.7：旧设备保留配置升级时迁移到 NPU 硬件 flow offload
install -m755 patches/uci-defaults/99-zz-zte-flow-offload \
      target/linux/zte/base-files/etc/uci-defaults/
#    h) v4.9：内置中国省/市/区县行政区数据（天气搜索精确到区县，MIT）
install -D -m644 weather/china_admin_divisions.json \
      target/linux/zte/base-files/etc/myos-weather/china_admin_divisions.json
install -D -m644 weather/LICENSE \
      target/linux/zte/base-files/etc/myos-weather/LICENSE

# 5. 配置 + 编译（三个型号分别构建；推荐各用独立构建树）
# --- F7015TV3 ---
cp config/zwrt-f7015tv3-openclash-myos.config .config
printf '1\n' > version          # 必须为数字，避免 ~unknown 或非数字 REVISION
make defconfig
make download -j8
make -j8
# --- F7005MV3 ---
# 推荐在另一份干净构建树中执行；如复用同一棵树，切换 .config 后重新 make defconfig，
# 并确认目标配置已变为 DEVICE_zte_f7005mv3 后再编译
cp config/zwrt-f7005mv3-openclash-myos.config .config
make defconfig
make -j8
# --- F7615UV3b（带 Wi-Fi 6）---
# 同样推荐独立构建树；切换后确认目标配置为 DEVICE_zte_f7615uv3b，
# 首次带无线包构建会额外下载 mt7916-firmware / prplmesh 等源码
cp config/zwrt-f7615uv3b-openclash-myos.config .config
make defconfig
make download -j8
make -j8
```

产物在 `bin/targets/zte/zx279133/`：

- F7015TV3：`zwrt-zte-zx279133-zte_f7015tv3-squashfs-sysupgrade.bin`、`zwrt-zte-zx279133-zte_f7015tv3-initramfs.itb`
- F7005MV3：`zwrt-zte-zx279133-zte_f7005mv3-squashfs-sysupgrade.bin`、`zwrt-zte-zx279133-zte_f7005mv3-initramfs.itb`
- F7615UV3b：`zwrt-zte-zx279133-zte_f7615uv3b-squashfs-sysupgrade.bin`、`zwrt-zte-zx279133-zte_f7615uv3b-initramfs.itb`

发布到 GitHub Release 时重命名，三个型号使用同一版本号：

```text
zwrt-f7015tv3-openclash-myos-<版本>-sysupgrade.bin
zwrt-f7015tv3-openclash-myos-<版本>-initramfs.itb
zwrt-f7005mv3-openclash-myos-<版本>-sysupgrade.bin
zwrt-f7005mv3-openclash-myos-<版本>-initramfs.itb
zwrt-f7615uv3b-openclash-myos-<版本>-sysupgrade.bin
zwrt-f7615uv3b-openclash-myos-<版本>-initramfs.itb
```

三份 `.config` 的差异：`f7015tv3` / `f7005mv3` 是两份无 Wi-Fi 配置，只有目标设备段落不同；`f7615uv3b` 除目标设备换成 `DEVICE_zte_f7615uv3b` 外，还启用了 MT7916 无线和 EasyMesh 相关包。推荐为每个型号保留独立构建树/容器。仅切换 `.config` 后重新编译也可以，但务必核对最终产物型号。

## 配置要点（v4.9）

- 三套 `.config`：`config/zwrt-f7015tv3-openclash-myos.config`（`DEVICE_zte_f7015tv3`）、`config/zwrt-f7005mv3-openclash-myos.config`（`DEVICE_zte_f7005mv3`）和 `config/zwrt-f7615uv3b-openclash-myos.config`（`DEVICE_zte_f7615uv3b`）；前两者只有目标设备段落不同，F7615UV3b 另外启用无线相关包
- `patches/0001-f7015tv3-u-boot-writable.patch` + `patches/0001-f7005mv3-u-boot-writable.patch` + `patches/0001-f7615uv3b-u-boot-writable.patch`：分别去掉各自机型 DTS 的 `u-boot` `read-only`；同一源码树需要同时应用三份补丁
- `patches/0002-myos-no-wireless.patch`：无 Wi-Fi 名单包含 `f7015tv3` / `f7005tv3` / `f7015uv3b` / `f7005mv3`，并保留 `/sys/class/ieee80211` 兜底。**`f7615uv3b` 故意不在名单里**：它带 MT7916 Wi-Fi，主题会检查 `/sys/class/ieee80211` 后按带 Wi-Fi 机型显示无线卡片和状态
- 三个型号发布版本同步：不修改 `include/version.mk`，固件内保持上游默认 `ZWRT 25.12-SNAPSHOT 1`；版本号只用于 Release 标签和文件名。`version` 文件必须保持数字 `1`（apk 版本约束）
- F7005MV3 双 USB（1× USB 3.0 + 1× USB 2.0）；镜像带 `kmod-usb-storage` / `kmod-usb-storage-uas` / `kmod-usb-ledtrig-usbport`
- F7615UV3b 带 MT7916 DBDC Wi-Fi 6：`.config` 启用 `wifi-scripts`、`wireless-regdb`、`iw`、`kmod-mt7915e`、`kmod-mt7916-firmware`、`wpad-openssl`、`zte-wlan-caldata`、`prplmesh`、`prplmesh-helper`（后两项是设备定义里的 `ZTE_WIFI_MESH_PACKAGES`）；`make defconfig` 会自动补齐 `kmod-cfg80211`、`kmod-mac80211`、`kmod-mt76-core`、`kmod-mt76-connac`、`hostapd-common`、`MAC80211_DEBUGFS`、`MAC80211_MESH` 等依赖。`iwinfo` CLI 未单独启用，`rpcd-mod-iwinfo` / `libiwinfo` 已由主题和 Vantage 拉入
- F7615UV3b 的分区与另两个型号不同（前 23 MiB 只读 + 尾部 1 MiB `bbt_reserved`，kernel `16 MiB @ 0x1700000`、ubi `216 MiB @ 0x2700000`），别混用偏移；Wi-Fi 校准在只读 `wlan` 分区
- F7615UV3b 的 MT7916 驱动、校准提取、EasyMesh 组件已编入镜像，但**上游标注测试中、FTTR 下行 mini-OLT 未适配，本仓库未实机验证**
- `CONFIG_PACKAGE_luci-theme-myos-new=y`（r12 无 Wi-Fi 主题 + no-wireless 补丁）
- `CONFIG_PACKAGE_luci-theme-vantage=y`、`CONFIG_PACKAGE_luci-app-vantage=y`（Vantage 1.5.1，主题 + Dashboard）
- `CONFIG_PACKAGE_luci-i18n-vantage-theme-zh-cn=y`、`CONFIG_PACKAGE_luci-i18n-vantage-zh-cn=y`（Vantage 中文语言包）
- Vantage 的依赖会拉入 `rpcd-mod-iwinfo`、`rpcd-mod-ucode`、`ucode-mod-uci`、`ucode-mod-ubus`、`ucode-mod-fs`、`ucode-mod-rtnl`、`ucode-mod-nl80211`；完整 `.config` 已包含后两项，`make defconfig` 不要把它们裁掉
- `patches/0005` + `20-zz-myos-theme-save` / `99-zz-myos-theme`：主题列表只保留 `Mos` 和 `Vantage`；升级时先保存 `luci.main.mediaurlbase`，再在主题包默认脚本之后恢复管理员当前主题。默认仍是 MYOS。v4.4 起 `99-zz` 不再因 marker 相同而提前退出，每次新 rootfs 都会恢复；只接受 `Mos`/`Vantage` 两个目标，避免恢复成 `design`
- `patches/0006`：上游 `30_luci-theme-vantage` 在新装时会自行把默认主题改成 Vantage，本固件改为只注册 `Vantage`，不修改 `mediaurlbase`
- `patches/0007`：Vantage 模板只在 `myos-new/home-mos` 视图上加载 MYOS 样式和 `layout.js`，并给 `<main id="maincontent">` 加 `myos-new`；Vantage 的 `<body>` 保持自身类名。外观模式由 Vantage 的 `data-darkmode` 同步到 MYOS 的 `data-appearance`
- `patches/0008`：首页标题在 MYOS/Vantage 下都注册为“首页”；品牌图固定从 `/luci-static/myos-new/` 读取；F7015TV3 等 `wireless_supported=false` 的机型隐藏无线卡片；设备信息里明确写“Mos 主题”
- `patches/0009`：MYOS 的全局/组件样式统一收进 `.myos-new` 作用域，`myos-new` 在 MYOS 主题下是 `<body>`、在 Vantage 下是 `<main>`；首页弹窗和拖拽提示挂载到 `.vt-main`，避免受 Vantage 外壳影响；同时更新样式与 `layout.js` 的缓存版本
- `patches/0010`：`.m-auth` 是登录页 `<body>` 自己的类，必须写成 `.myos-new.m-auth`（不能是后代 `.myos-new .m-auth`）；同时更新 MYOS 的 `style.css` 查询版本
- `patches/0011`：MYOS 的侧栏脚本 `app-shell.js` 把 `admin/dashboard` 加入 `suppressed`；Vantage 主题使用自己的菜单脚本，因此 Vantage 下 Dashboard 仍保留
- `patches/0012`：已登录时，MYOS 的 `header.ut` 在路径为 `/admin` 或 `/admin/dashboard` 时立即 `location.replace('/admin/myos')`，登录后的默认落地页也回到 Mos 首页；未登录的登录页（`blank_page`）不执行该脚本
- `patches/0013`：ZTE ZX279133 没有 TurboACC/MediaTek HNAT 的 ubus 接口。MYOS 首页的加速卡片在原有接口都没有结果时，读取 `firewall.@defaults[0]` 的 `flow_offloading`/`flow_offloading_hw` 与 `/proc/net/nf_flowtable_summary`，显示 NPU 已启用、待机、未接管或 NPU 未启用
- `patches/0014`：LuCI `ui.js` 的 `cbi-dropdown` 原本只用滚动容器的完整高度判断空间；页面本身比视口长时，靠近窗口底部的菜单会按页面剩余空间继续向下展开，结果超出可视区域。现在把可用空间限制为滚动容器与可视窗口的交集，下方不够时向上展开，最大高度也只取可见区域
- `patches/0015`：Mos 的 `.cbi-section` 卡片使用 `backdrop-filter` 毛玻璃，本身会创建 stacking context；下拉菜单即使 `z-index` 很高，也会被限制在卡片内部，被后面的毛玻璃卡片盖住。新增 `.cbi-section:has(.cbi-dropdown[open]){position:relative;z-index:50}`，只在下拉打开时抬升当前卡片，层级高于后续卡片但低于工具栏（60）和侧栏（100）；同时把 `refine.css` 缓存版本改为 `20261230-dropdown-layer`
- `patches/0016`：天气城市搜索不再调用 Open-Meteo Geocoding，也不再使用 IP 自动定位；`/admin/myos/weather_search` 直接读取内置中国行政区数据，按省/市/区县路径匹配并返回 `label`（如 `广东省 · 珠海市 · 香洲区`），最多返回 40 条并带 `total`。`save_weather_city` 要求 `province/city/district` 三段完整并保存 `weather_district`、`weather_adcode`；旧的市级/自动定位记录因为没有 `weather_district` 会被忽略，左下角会提示重新手动选择。前端提交三级字段，卡片按省/市/区县显示并去重；`.m-weather-dialog` 使用 `position:fixed; inset:0; margin:auto` 显式居中，桌面与手机视口均保持居中
- `weather/`：内置 `china_admin_divisions.json`（34 省级 / 365 地级 / 2907 县级，3306 条，MIT，来自 gonghuaze999-design/china-admin-divisions）；只把 `level=district` 的记录用于天气搜索；同时安装 `LICENSE`，说明见 `weather/README.md`
- `99-zz-zte-flow-offload`（v4.7）：保留配置升级可能沿用旧 `/etc/config/firewall` 的 `flow_offloading=0`、`flow_offloading_hw=0`。首次启动且没有 `luci.main.zte_flow_offload_default` 标记时把两项设为 `1`；标记保存后不再覆盖用户之后的手动开关。旧配置升级后无需重新刷机或手动改 UCI，NPU 即可接管直连转发
- 2.5G 口协商 2500 Mbps 但直连测速约 800 Mbps：先查上述两个 offload 开关和 `/proc/net/nf_flowtable_summary`。OpenClash 代理流量会重定向到用户态 `:7892`，不经过 flowtable，不能用 NPU offload 加速；国内直连放行流量可以。完整排查见 `docs/NETWORK-PERFORMANCE.md`
- 天气城市由用户在左下角天气卡片手动搜索选择（内置中国行政区数据，精确到区县）；保存到 `luci.main.weather_city/region/district/adcode/lat/lon`。旧的 city-level 记录没有 `weather_district`，会被忽略并提示重新选择；天气数值由 Open-Meteo 提供
- Vantage Dashboard 占用 `/admin/dashboard`（菜单覆盖），MYOS 首页仍是 `/admin/myos`，且 v4.4 起在 Vantage 侧栏“首页”中以 Vantage 外壳渲染；无 Wi-Fi 的 F7015TV3 / F7005MV3 上 `luci.vantage wireless` 返回空对象，面板走 wired-only 降级；F7615UV3b 带 Wi-Fi，不强制降级
- 光功率偏移 (`pon.main.ddm_rx_offset` / `ddm_tx_offset`) 不改链路，只改读数；F7015TV3 本机 OEM 补偿关闭的情况见 `docs/OPTICAL.md`
- 镜像内置 `/etc/sqm-npu/oaf.db`（见 `oaf/README.md`；重新生成用 `tools/convert_oaf.py` + ZWRT 的 `compile-oaf-db.py`）
- `CONFIG_PACKAGE_luci-app-openclash=y`（会自动拉起 `ruby`、`ruby-yaml`、`dnsmasq-full`、`bash`、`curl`、`unzip`、`kmod-npu-tun`(PROVIDES kmod-tun) 等）
- `CONFIG_PACKAGE_miniupnpd-nftables=y`（UPnP IGD + PCP/NAT-PMP，自动拉起 `libcap-ng` / `libuuid`；与 fw4/nftables 集成）
- `CONFIG_PACKAGE_luci-app-upnp=y`、`CONFIG_PACKAGE_luci-i18n-upnp-zh-cn=y`（LuCI 页面与中文翻译）
- `patches/0003-zte-reject-raw-fit-sysupgrade.patch`：`platform_check_image` / `platform_do_upgrade` 拒绝原始 FIT/initramfs；`sysupgrade` 只能使用完整 tar
- **`# CONFIG_RUBY_ENABLE_YJIT is not set`**：ruby 默认开 YJIT 会把 `rust/host` 拉进来（241 MB 源码 + 几十分钟编译）；OpenClash 不需要 YJIT，关掉即可。
- 已删除 nikki 相关包（`nikki` / `luci-app-nikki` / `mihomo-meta` / `yq-prebuilt`）。

## 已知坑（实测踩过的）

| 现象 | 原因 | 处理 |
| :--- | :--- | :--- |
| `configure: error: you should not run configure as root` | root 编译被 tar configure 拒绝 | 建普通用户、`chown -R` 后用 builder 编译 |
| `apk mkpkg ... package version is invalid`（`…~unknown`） | 源码没有 `.git`，`getver.sh` 回落 `unknown` | 放一个内容为 `1` 的 `version` 文件 |
| `Could not resolve host` | 容器 DNS 失效（colima 重启后） | `printf 'nameserver 223.5.5.5\nnameserver 1.1.1.1\n' > /etc/resolv.conf` |
| `zlib` 补丁 004/005 `Hunk FAILED` | 上游把 zlib 从 1.3.1 升到 1.3.2，但旧树里残留了 1.3.1 的补丁（新版上游已删除整套 zlib 补丁） | 覆盖式同步后要**删除上游已移除的旧文件**；新版 zlib 无需任何补丁 |
| `dropbear` 补丁 `0001-…` 失败 | 同上：上游新版 dropbear 2026.95 已删除 0001–0008 补丁 | 删掉残留旧补丁（保留 100+/600/900/901） |
| `feeds/packages/rust [host]` 长时间卡住 / `rustc-1.96.0-src.tar.xz` 下不动 | ① ruby YJIT 拉入 rust；② 大文件下载被 curl 限时打断 | 关 YJIT；大文件用不限时的 `/usr/bin/curl` 手工下到 `dl/` 并核对 `PKG_HASH` |
| `make download` 卡死 | 某些源零速率，curl 只有 connect-timeout | curl 垫片加 `--max-time`/`--speed-limit`，并设 `DOWNLOAD_MIRROR=https://sources.cdn.openwrt.org` |
| 两个 `make -j8` 同时跑 | 前一次失败后的子任务还在跑 | 杀干净旧进程树再重跑 |
| 切换目标型号后 kernel 重新解包编译 | `DEVICE_zte_f7015tv3` / `DEVICE_zte_f7005mv3` / `DEVICE_zte_f7615uv3b` 的配置和 DTS 变化导致 `target/linux` 重编 | 正常现象；等待完成并核对最终产物文件名包含正确型号，避免误发成另一个型号 |
| 三个型号的发布号不一致 | 分别打了不同标签或只改了一个仓库的文件名 | 三个型号共用同一个发布版本号和 Release；版本只体现在标签/文件名，固件内保持上游默认 `ZWRT 25.12-SNAPSHOT 1` |
| F7615UV3b 首次带无线编译时下载量变大 | 需要 `mt7916-firmware`、`prplmesh` 等新源码包 | 预留磁盘与时间，先 `make download -j8` 再编译；只在 `dl/` 缺包时才会下载 |
| 把 F7615UV3b 当成无 Wi-Fi 机型 | 误把 `f7615uv3b` 加入 `0002` 的 no-wireless 名单，或没启用无线包 | 不加入名单；确认 `.config` 里 `CONFIG_PACKAGE_kmod-mt7915e=y` 等无线包存在，镜像内 `ls /sys/class/ieee80211` 应有无线设备（实机） |
| `defunct` 进程导致 make 卡住 | 僵尸进程耗尽 jobserver token | 重启容器 |
| `no rule` / `tmp` permission denied | 清理 `tmp` 后 `/build` 所有者变了 | `chown -R builder:builder /build` |
| `sysupgrade` 接受了 `initramfs.itb`，重启后内核 panic | `nand_do_flash_file()` 把原始 FIT 当作 kernel-only 升级，创建 UBI `kernel` 卷并删除 `rootfs` | v4.2 的 `platform_check_image` 已拒绝 raw FIT；旧版本救砖见对应机型排错文档（F7015TV3：`docs/TROUBLESHOOTING.md`；F7005MV3：`docs/f7005mv3/TROUBLESHOOTING.md`）第 8 节 |
| 升级后主题列表出现两个 Mos（`Mos`、`MYOS_NEW`） | 主题包的 `99-myos-new` 注册 `Mos`，旧的 `99-zz-myos-theme` 又注册 `MYOS_NEW`，二者指向同一份 `myos-new` | v4.3 的 `0005` 删除 `MYOS_NEW`；v4.4 的 `99-zz-myos-theme` 只保留唯一的 `Mos`（marker `myos-v4`） |
| 保留配置升级后默认主题被改回 `design` | 新 rootfs 上没有 `Design` 条目时，`30_luci-theme-design` 会把 `mediaurlbase` 写成 `/luci-static/design`；`30_luci-theme-bootstrap` 也可能重置。v4.3 的旧 `99-zz` 在 marker 仍为 `myos-v3` 时提前退出 | v4.4 的 `99-zz-myos-theme` **不再按 marker 跳过**：先由 `20-zz-myos-theme-save` 在 30_* 前保存，再在 98/99 后恢复；只允许 `/luci-static/myos-new` 或 `/luci-static/vantage` |
| 安装 Vantage 后默认主题被切到 Vantage | 上游 `30_luci-theme-vantage` 在新装且条目不存在时设置 `luci.main.mediaurlbase=/luci-static/vantage` | 使用 `0006` 补丁后的注册脚本；只 `set luci.themes.Vantage`，不写 `mediaurlbase` |
| 天气显示 Taipei 等错误城市 | 旧实现由服务端用 IP 库（`ipwho.is` / `ipapi.co`）定位，PPPoE 出口位置不可靠 | v4.3 `0004` 已移除 `weather_locate`；用户在天气卡片搜索/选择城市，写入 UCI；检查 `uci show luci.main | grep weather` |
| Vantage 下点“首页”出现巨型图标、页面被撑到数万像素高 | `/admin/myos` 是 MYOS 自带布局的 view，Vantage 不加载 MYOS 的 CSS/`layout.js`，SVG 失去尺寸约束 | 用 `0007` 仅在 `myos-new/home-mos` 上条件加载 MYOS 样式和 `layout.js`；用 `0009` 把 `myos-new` 作用域放到 `<main>` 并隔离全局样式 |
| Vantage 首页的 Mos 品牌图 404 | 首页用 `L.media('brand.png')`，在 Vantage 下指向 `/luci-static/vantage/brand.png` | `0008` 改为固定读取 `/luci-static/myos-new/` 下的图片；`product` 图同理 |
| Vantage 首页左侧“状态/系统/服务/网络”等按钮出现 MYOS 圆角边框、底色，顶栏搜索/按钮样式也被改写 | MYOS 的 `button`、`input`、`a` 等全局规则随样式一起加载，直接命中了 Vantage 外壳 | `0009` 为这些规则加 `.myos-new` 前缀，并把该 class 从 `<body>` 移到首页 `<main>`；`.myos-new` 在 MYOS 主题下仍在 `<body>`。弹窗/拖拽提示挂到 `.vt-main`，图片/样式缓存版本同步更新 |
| Mos 登录页卡片卡在左上角、页面大面积空白 | `.m-auth` 是 `<body>` 自身的状态类；v4.5 的作用域改写把它变成了后代选择器 `.myos-new .m-auth`，登录网格布局没有命中 | `0010` 改为 `.myos-new.m-auth`；登录页的 `min-height`、grid 居中和 padding 恢复，同时更新 MYOS 的 `style.css` 查询版本 |
| Mos 主题按 Vantage 的“Dashboard”会跳到“概览” | Vantage 应用注册了全局的 `admin/dashboard` 菜单；Vantage 的 overview 视图检测到当前不是 Vantage 主题时，会按上游设计退回 LuCI 的 Dashboard/Status→Overview | `0011` 在 MYOS 的菜单脚本里隐藏该入口；`0012` 让 Mos 下访问 `/admin`、`/admin/dashboard` 直接回到 `/admin/myos`。Vantage 主题下菜单和 Dashboard 保持不变 |
| 用菜单 `depends.uci` 按 `mediaurlbase` 隐藏 Vantage Dashboard 后，切换主题时菜单不更新 | `/tmp/luci-indexcache.*` 只按菜单文件集合做缓存键，节点 `satisfied` 结果会被缓存，切换主题后可能仍沿用旧结果 | 不要用 UCI 主题值做菜单依赖；在 MYOS 的 `app-shell.js` 前端过滤，并用 MYOS 模板的路径跳转兜底（`0011` + `0012`） |
| 新 rootfs 默认 `flow_offloading=1/1`，但保留配置升级后仍是 0/0，2.5G 口约 800 Mbps | 保留配置升级保留旧 `/etc/config/firewall`；firewall4 包默认值不会覆盖已有配置；NPU/flowtable 没启用 | `99-zz-zte-flow-offload` 一次性迁移两个开关并把标记写入 `luci.main`；用 `nft list flowtables` 和 `/proc/net/nf_flowtable_summary` 验证 `hw` 计数 |
| Mos 的“流量卸载类型”等下拉菜单只有部分选项可见，后面卡片像盖住了菜单 | ① `backdrop-filter` 卡片创建 stacking context，菜单被困在卡片内部；② `cbi-dropdown` 按滚动容器整页高度算空间，窗口底部附近不向上翻转 | `0014` 把可用空间改成容器与可视窗口的交集并自动向上展开；`0015` 给包含打开下拉的 `.cbi-section` 临时 `z-index:50` 抬升层级，低于工具栏 60、侧栏 100 和弹窗 1000 |
| 天气只显示到城市，搜索弹窗位置不对，或旧天气看起来仍像自动定位 | 旧版依赖 IP 自动定位/Open-Meteo 城市级搜索；v4.9 改为内置行政区数据和手动区县选择，旧记录没有 `weather_district` 字段 | `0016` + `weather/china_admin_divisions.json`；必须重新在“选择城市”中选择到区县；弹窗显式 `position:fixed; inset:0; margin:auto`；旧 city-level 的 `luci.main.weather_*` 会被忽略 |

## 备注

- 三份 `.config` 对应的 `0001` 补丁都已让各自机型的 u-boot 分区可写，便于在内存版里改 U-Boot env。
- 编译产物里 `luci-app-openclash` 只有界面与脚本，**Clash 内核不在固件里**，需要首次运行时在线下载。
- `initramfs.itb` 约 24 MB（F7615UV3b 带无线包，约 29 MB）> 最终 kernel 槽 16 MB，不能作为 sysupgrade 包，也不能放进最终的 kernel 分区。F7015TV3 原厂免拆流程要用的 `kinit` 引导请用 15.5 MB 的旧内存版（见 `docs/NO-SERIAL.md`）；F7005MV3 原厂免拆流程会临时写入原厂空闲的 40 MiB kernel1/kernel2 槽，再由 U-Boot 的 `nand read` / `bootm` 引导（见 `docs/f7005mv3/NO-SERIAL.md`），TTL 兜底见 `docs/f7005mv3/FLASH-TTL.md`；F7615UV3b 原厂首次刷入见 `docs/f7615uv3b/FLASH-TTL.md`。
- **不要用 `sysupgrade` 刷 `initramfs.itb`**：只能刷 `…-sysupgrade.bin`。v4.2 起原始 FIT/initramfs 会被升级校验拒绝。

# 2.5G 网口吞吐与 NPU 硬件 offload

## 现象

`lan1`（RTL8221B）已协商 `2500 Mbps`，但经路由器转发的测速只有约 `800 Mbps`。
链路协商、光模块、NPU 固件和自检都正常，问题在转发路径没有使用 NPU。

## 根因

ZX279133 的硬件转发链路是：

`nf_flow_table`（firewall4 flowtable）→ `fnoffload.ko` → `npu.ko`

设备上这些模块和 `nft_flow_offload` 都已经加载，`zwrt-ppu-selftest --all` 的
NPU/PPU/PON 项目也都是 PASS。但持久化的 `/etc/config/firewall` 里仍然是：

```text
firewall.@defaults[0].flow_offloading='0'
firewall.@defaults[0].flow_offloading_hw='0'
```

因此 firewall4 不会生成 flowtable，`forward` 链没有 `flow add @ft`，
`/proc/net/nf_flowtable_summary` 一直是 `status=warming connections=0 hw=0 sw=0`。
所有 LAN↔WAN 转发都要经过双核 Cortex-A53 的软件协议栈；硬件 offload
关闭时测速只有约 800 Mbps，与这条软件路径的表现一致。

firewall4 的新 rootfs 默认配置其实是 `flow_offloading=1` +
`flow_offloading_hw=1`，但保留配置升级会保留下旧固件的
`/etc/config/firewall`，默认值不会自动迁移。

## 处理（继承自 zte-7015tv3 v4.7，v4.9 同样包含）

`patches/uci-defaults/99-zz-zte-flow-offload` 在首次启动时检查
`luci.main.zte_flow_offload_default`：

- 没有迁移标记时，把防火墙的 `flow_offloading` 和 `flow_offloading_hw`
  都设为 `1`，提交后再写入迁移标记；
- 标记存在时不再覆盖用户的设置，之后在 LuCI 里手动关闭硬件加速不会被升级改回去；
- 标记放在 `luci.main`，不往 `firewall` 里塞自定义字段，避免 fw4 报未知选项警告。

新装镜像本来就有两个默认值 `1`；这个脚本主要解决保留配置升级的旧设备。

## 验证

```sh
uci -q get firewall.@defaults[0].flow_offloading
uci -q get firewall.@defaults[0].flow_offloading_hw

nft list flowtables
nft list chain inet fw4 forward | head -12

cat /proc/net/nf_flowtable_summary
cat /proc/net/nf_flowtable_clients
zwrt-ppu-selftest --all | tail -5
```

开启后应看到 flowtable 带 `flags offload`，`forward` 链有
`flow add @ft`，摘要为 `status=ok`，并且有流量时 `hw=` 会随连接数增长。
本机在 2026-12-30 临时开启后实测客户端 `192.168.1.101` 的 79 条转发连接
全部是 `hw_connections=79 sw_connections=0`，OpenClash 的 nft 链也保留。

## 与 OpenClash 的关系

OpenClash 是在 `prerouting` 阶段把命中代理规则的 TCP/UDP 重定向到本机
`:7892`（Clash 用户态），这些流量不会进入 `forward` 链，因此**不能**
被 NPU flow offload 加速。OpenClash 的规则会先放行中国 IP 和本地网络，
这部分直连流量返回正常转发路径后可以进入 NPU。

所以：

- 国内直连测速应该能跑满千兆，且正常时 `hw` 计数会增长；
- 如果测速目标/测速节点走了代理，速度取决于代理节点带宽和双核 CPU 上的
  Clash 处理能力，开硬件 offload 无法解决；
- 固件不会自动关闭 OpenClash。需要验证纯宽带能力时，临时停用 OpenClash
  或使用国内直连测速节点再测一次。

## 其他检查项

目前 `lan1`/`pon` 的中断都在 CPU0，所有 RPS/XPS 为 0，CPU 最高频率为
1.0 GHz。硬件 offload 正常时这些不构成转发瓶颈；软件路径（包括 Clash
用户态代理）仍然受它们影响。先解决 offload 未开启的根因，不建议为了让
RPS 计数好看而盲目改中断亲和性，避免引入乱序和稳定性问题。

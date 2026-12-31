# 光功率偏弱排查记录

> 本文记录的是 F7015TV3 的排查结果；F7005MV3 的硬件差异见 [f7005mv3/README.md](f7005mv3/README.md)。

适用：ZTE ZXHN F7015TV3（GN28L97 BOSA，XG-PON）。记录时间：2026-12-29，固件 v4.4。

## 本次结论

- 当前链路正常注册在 **O5**；`LOS=0`，PLL/CDR/SYNC 锁定，`fifo_recoveries=0`、`o5_stall_recoveries=0`、`deactivate_cnt=0`，`pon`/`pon.41` 没有错误包增长。
- 接收光功率 **RX -26.38 dBm**，发送光功率 TX 约 **1.4–1.9 dBm**，偏置电流 **11.7–11.9 mA**，模块温度 **54.44 °C**，Vcc **3.34 V**。读数多次采样稳定。
- **这不是本机缺少 OEM 补偿造成的假低读数**：`zte-ponctl status --json` 显示 `calibrated=true`、`ddm_rx_offset=0`、`ddm_tx_offset=0`，原始读数与最终读数一致（`-26.38`）。本机刷机前备份的原厂用户配置 `db_user_cfg.xml` 中 `OPTICAL` 表为：
  - `OptiCompensateCtrl=0`
  - `comp1..comp5=0`
  - `Tcomp1..Tcomp5=0`
  - `Rcomp1..Rcomp5=0`
  - `RxOffset=0`

  原厂用户配置本身没有启用 RX/TX 补偿，所以不能把网络上常见的 +6.6 dB 补偿直接套到这台设备上。

- 当前收光余量偏低，但链路尚无活跃误码。更像是 **ODN/连接器/跳纤侧的额外衰减**，或本机 BOSA 接收侧老化；仅凭 ONT 读数无法区分，需要现场比对。
- 光功率偏移只改变读数，不改变激光器或 APD 的实际接收状态。在没有同纤原厂读数对照前，**不要用 `ddm_rx_offset` 把读数“调高”**。

## 上游同类问题

ZWRT 上游 issue [#127](https://github.com/fxfall/ZWRT/issues/127) 记录过 F7015TV3 在 **10G-EPON** 下 OEM 显示 RX -19.96 dBm、ZWRT 读取 A2h 原始值 -26.58 dBm 的差异。原因是那台机器的 OEM 用户态通过 CSP DB 下发了 RX/TX 补偿，而 ZWRT 当时只读原始 A2h。上游随后在 `zte-pon-tools` 中加入了 `pon.main.ddm_rx_offset` / `ddm_tx_offset`（默认 0）以及 raw 字段。

本次设备的 XG-PON 用户配置里补偿是关闭的，因此不能直接复用 issue 中 10G-EPON 的 `+6.62 dB` 值。若你在原厂固件、同一根光纤上明确读到约 -20 dBm，而本固件仍为 -26 dBm，请保留该对照并按 OEM 的 CSP 补偿路径继续排查。

## 复现读数

```sh
zte-ponctl status --json
zte-ponctl ddm --raw
zte-ponctl ddm
zte-ponctl status | grep -E 'PON Mode|Optical DDM|Optical calibration|Netdevs'
uci show pon.main | grep -E 'ddm_(rx|tx)_offset'
```

## 现场排查顺序

1. 断光后清洁 ONT 端和分光器/终端盒的 SC/APC 端面（无水酒精 + 无尘棉签/专用清洁笔），确认使用 APC 绿色接头，重新插紧。
2. 检查尾纤/皮线弯曲半径，不要小于约 30 mm；排除被门夹、扎带勒紧、盘纤半径过小。
3. 检查是否额外串了分光器、衰减器、转接头或劣质跳纤。1:2 分光器本身就会带来约 3.5–4 dB 损耗，先临时直连测试。
4. 换一根确认完好的跳纤，并尝试分光器的另一个端口/另一芯；同时避免在测试时改错 OLT 注册数据。
5. 请装维用光功率计在同一根光纤上测量，并让同一分光器端口上的另一台正常 ONU 对比：
   - 另一台也低（约 -26 dBm）：问题更可能在上联 OLT、分光器或 ODN 总衰耗；
   - 另一台正常（约 -20 dBm），只有这台低：重点检查本机端面/跳纤和 BOSA 接收通路。
6. 若清洁、换纤、换分光器口后仍低且开始出现 `fifo_recoveries`/误码/掉线，联系运营商检查 OLT PON 口或更换 ONT。

> 后端工具位置：`zte-ponctl`、`zte-pon-debug`、`ponctl`；DDM 原始值由 `/sys/kernel/debug/zx279133_pon/status` 和 BOSA I2C 读取。不要修改 `parameter tags`（mtd2）里的出厂校准数据。

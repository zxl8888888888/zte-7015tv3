# 中国行政区划数据

本目录用于 Mos 左下角天气的**手动城市选择**。搜索不再按 IP 自动定位，也不依赖在线城市搜索接口；用户输入城市或区县名称后，从内置的省 / 市 / 区县数据中选择，并保存到区县级。

- 数据来源：[gonghuaze999-design/china-admin-divisions](https://github.com/gonghuaze999-design/china-admin-divisions)
- 数据版本：2026-01-12（README 标注的记录数：34 省级、365 地级、2907 县级，共 3306 条）
- 许可：MIT，Copyright (c) 2026 gonghuaze999，见同目录 `LICENSE`
- 原始文件：`china_admin_divisions.json`（SHA256 `484e0df5ce56f3f02635f12aa5d8323a1791784b9b37abd56c6e9e85696b6a9a`）

固件只保留并使用 `level=district` 的记录来生成搜索结果。每条结果包含省级、地级、区县级名称和坐标；天气卡片显示 `省 · 市 · 区县`（相邻重名会合并，例如 `北京市 · 东城区`）。坐标直接用于 Open-Meteo 天气查询，因此天气定位精度从城市级提升到区县级。

安装路径：

```text
/etc/myos-weather/china_admin_divisions.json
/etc/myos-weather/LICENSE
```

构建时复制命令见 `docs/BUILD.md` 第 4 步。

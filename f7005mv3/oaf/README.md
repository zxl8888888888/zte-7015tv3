# oaf.db — ZTE 智能 SQM (ZOAF v2) 应用特征库

由 [zxl8888888888/m-os-behavior-management](https://github.com/zxl8888888888/m-os-behavior-management)
的 `oaf-feature-lib/data/*.txt` 转换编译而来：

- 应用：**887**（16 个分类）
- 域名规则：**1466** 条
- 目标格式：`ZOAF` v2（`/etc/sqm-npu/oaf.db`），由 ZWRT 的
  `package/zte/sqm-npu-policy/scripts/compile-oaf-db.py` 编译
- 生成文件：`signatures.src`（ZOAF 文本签名源）与本目录的 `oaf.db`（37,796 字节）

## 重新生成

```bash
python3 tools/convert_oaf.py /path/to/m-os-behavior-management/oaf-feature-lib/data /tmp/signatures.src
python3 /path/to/ZWRT/package/zte/sqm-npu-policy/scripts/compile-oaf-db.py \
    -i /tmp/signatures.src -o oaf.db
```

然后把 `oaf.db` 放到 `target/linux/zte/base-files/etc/sqm-npu/oaf.db` 再编译固件。

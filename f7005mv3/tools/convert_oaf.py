#!/usr/bin/env python3
"""Convert M-OS oaf-feature-lib data/*.txt into ZOAF signatures.src text."""
import re
import sys
from pathlib import Path

DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
    "/Users/zxl8888888888/zwrt-build/m-os-behavior-management/oaf-feature-lib/data")
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/signatures.src")

# M-OS class key -> ZOAF #class alias (ZOAF maps alias to category + default target)
CLASS_MAP = {
    "chat": "chat",        # -> 社交通讯 q2
    "game": "game",        # -> 游戏对战 game
    "video": "video",      # -> 影音流媒 q4
    "shopping": "shopping",# -> 网页资讯 q3
    "music": "video",      # -> 影音流媒 q4
    "job": "work",         # -> 办公协作 q1
    "download": "download",# -> 高速下载 bulk
    "website": "web",      # -> 网页资讯 q3
    "learning": "web",
    "life": "web",
    "tools": "dev",        # -> 办公协作 q1
    "news": "news",        # -> 网页资讯 q3
    "adult": "video",
    "finance": "web",
    "ai": "web",
    "email": "work",
}

def sanitize_name(n: str) -> str:
    n = n.strip()
    # ZOAF splits class prefix on '/', '·', '|'; ':' '[' ']' break the line regex
    n = re.sub(r"[/·|:\[\]]", " ", n)
    return re.sub(r"\s+", " ", n).strip()

lines = []
app_count = 0
domain_count = 0
for f in sorted(DATA.glob("*.txt")):
    cur_class = None
    for raw in f.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("@class"):
            parts = line.split("|")
            if len(parts) >= 3:
                key = parts[2].strip().lower()
                z = CLASS_MAP.get(key)
                if z:
                    lines.append(f"#class {z}")
                    cur_class = key
                else:
                    cur_class = None
            continue
        if line.startswith("#"):
            continue
        if "|" not in line:
            continue
        parts = line.split("|", 2)
        if len(parts) < 3:
            continue
        appid, name, doms = parts[0].strip(), parts[1].strip(), parts[2].strip()
        if not appid.isdigit() or cur_class is None:
            continue
        name = sanitize_name(name)
        if not name:
            continue
        doms = [d.strip().lower() for d in doms.split(",") if d.strip()]
        if not doms:
            continue
        lines.append(f"{appid} {name}:[tcp_udp;;;{','.join(doms)};;]")
        app_count += 1
        domain_count += len(doms)

OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"apps={app_count} domains={domain_count} classes={sum(1 for l in lines if l.startswith('#class'))} -> {OUT}")

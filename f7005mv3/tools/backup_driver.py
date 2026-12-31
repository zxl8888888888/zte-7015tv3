#!/usr/bin/env python3
"""Back up selected MTD partitions from a stock ZTE ONU over telnet + TFTP.

Requires:
  - a temporary/root telnet account on the ONU (see docs/NO-SERIAL.md)
  - tools/tftp_recv2.py running on the PC, listening on an unprivileged port
    (busybox tftp accepts an explicit port: tftp -p -l FILE -r NAME HOST PORT)

Environment overrides:
  ONU_HOST (default 192.168.1.1), ONU_USER, ONU_PASS, ONU_PORT (23)
  PC_IP, PC_TFTP_PORT (default 6900)
"""
import os
import socket
import sys
import time

HOST = os.environ.get("ONU_HOST", "192.168.1.1")
PORT = int(os.environ.get("ONU_PORT", "23"))
USER = os.environ.get("ONU_USER", "")
PASS = os.environ.get("ONU_PASS", "")
PEER = os.environ.get("PC_IP", "192.168.1.100")
TPORT = os.environ.get("PC_TFTP_PORT", "6900")

# (mtd index, output name, size in MiB) - adjust to your model's /proc/mtd
PARTS = [
    (1, "mtd1_u-boot", 3),
    (2, "mtd2_others", 2),
    (3, "mtd3_parameter_tags", 4),
    (4, "mtd4_wlan", 4),
    (8, "mtd8_dbus", 2),
    (5, "mtd5_usercfg", 8),
]

s = socket.create_connection((HOST, PORT), timeout=8)
s.settimeout(1.5)


def clean(b):
    out = bytearray()
    i = 0
    while i < len(b):
        if b[i] == 255 and i + 1 < len(b):
            c = b[i + 1]
            if c in (251, 252, 253, 254):
                i += 3
                continue
            if c == 250:
                j = i + 2
                while j + 1 < len(b) and not (b[j] == 255 and b[j + 1] == 240):
                    j += 1
                i = j + 2
                continue
            i += 2
            continue
        out.append(b[i])
        i += 1
    return out.decode("utf-8", "replace")


def drain(t):
    end = time.time() + t
    buf = b""
    while time.time() < end:
        try:
            d = s.recv(16384)
            if not d:
                break
            buf += d
            end = time.time() + 0.5
        except socket.timeout:
            pass
    return clean(buf)


buf = drain(3)
if "ogin" in buf:
    s.sendall(USER.encode() + b"\r\n")
    time.sleep(0.5)
    buf += drain(2)
if "assword" in buf:
    s.sendall(PASS.encode() + b"\r\n")
    time.sleep(1.0)
    buf += drain(3)
if "/ #" not in buf and "#" not in buf:
    print("LOGIN FAILED", buf[-300:])
    sys.exit(1)
print("logged in")

for mtd, name, size_mb in PARTS:
    print(f"=== {name} ===")
    s.sendall(f"cat /dev/mtd{mtd} | gzip -1 > /tmp/b.gz; ls -l /tmp/b.gz".encode() + b"\r\n")
    time.sleep(1)
    out = drain(25)
    print(out.strip()[-200:])
    s.sendall(f"tftp -p -l /tmp/b.gz -r {name}.gz {PEER} {TPORT}".encode() + b"\r\n")
    wait = size_mb * 1024 / 14 + 100
    time.sleep(2)
    out = drain(wait)
    print(out.strip()[-200:])
    s.sendall(b"rm -f /tmp/b.gz\r\n")
    time.sleep(1)
    drain(3)
    print(f"=== {name} done ===")

s.close()
print("ALL DONE")

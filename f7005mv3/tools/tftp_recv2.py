#!/usr/bin/env python3
"""Minimal TFTP receiver: ACKs from the same socket (busybox-compatible),
writes blocks to disk in order as they arrive."""
import hashlib
import os
import socket
import struct
import sys

BIND = sys.argv[1] if len(sys.argv) > 1 else "0.0.0.0"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 6900
OUT = sys.argv[3] if len(sys.argv) > 3 else "./onu_backup"

os.makedirs(OUT, exist_ok=True)
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
sock.bind((BIND, PORT))
sock.settimeout(2.0)
print(f"[*] receiver {BIND}:{PORT} -> {os.path.abspath(OUT)}", flush=True)


def ack(block, addr):
    sock.sendto(struct.pack("!HH", 4, block), addr)


while True:
    try:
        pkt, addr = sock.recvfrom(65536)
    except socket.timeout:
        continue
    if len(pkt) < 4 or struct.unpack("!H", pkt[:2])[0] != 2:
        continue
    filename = (pkt[2:].split(b"\x00")[0] or b"unnamed.bin").decode("latin1")
    path = os.path.join(OUT, os.path.basename(filename))
    print(f"[>] WRQ {filename} from {addr[0]}:{addr[1]}", flush=True)
    ack(0, addr)
    expect = 1
    pending = {}
    last = 0
    idle = 0
    h = hashlib.sha256()
    total = 0
    with open(path, "wb") as f:
        while idle < 8:
            try:
                pkt, addr = sock.recvfrom(65536)
            except socket.timeout:
                idle += 1
                continue
            idle = 0
            if len(pkt) < 4 or struct.unpack("!H", pkt[:2])[0] != 3:
                continue
            blk = struct.unpack("!H", pkt[2:4])[0]
            data = pkt[4:]
            if blk == last:
                ack(blk, addr)
                continue
            if blk == expect:
                f.write(data)
                h.update(data)
                total += len(data)
                last = blk
                expect = (blk + 1) & 0xFFFF
                ack(blk, addr)
                while expect in pending:
                    d = pending.pop(expect)
                    f.write(d)
                    h.update(d)
                    total += len(d)
                    last = expect
                    expect = (expect + 1) & 0xFFFF
                if len(data) < 512:
                    break
                if total % (2 << 20) < 512:
                    print(f"[.] {filename}: {total} bytes", flush=True)
            else:
                pending[blk] = data
                ack(blk, addr)
    print(f"[+] {os.path.basename(path)} bytes={total} sha256={h.hexdigest()}", flush=True)

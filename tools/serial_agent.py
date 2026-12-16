#!/usr/bin/env python3
"""Serial console agent for ZWRT flashing.

Keeps one exclusive handle on the USB-TTL port, mirrors everything to a log,
and executes commands appended to a command file.

Usage:
    serial_agent.py <tty> <logfile> <cmdfile>

Command file protocol (one per line, appended):
    @INTERRUPT <seconds>   hammer CR to break U-Boot bootdelay
    @WAIT <seconds>
    @REBOOT                (no-op marker, just logged)
    anything else          sent verbatim followed by CR
"""
import os
import sys
import time

import serial

TTY = sys.argv[1]
LOG = sys.argv[2]
CMD = sys.argv[3]
STOP = CMD + ".stop"

ser = serial.Serial(TTY, 115200, timeout=0.05, bytesize=8, parity="N",
                    stopbits=1, xonxoff=False, rtscts=False, dsrdtr=False)

logf = open(LOG, "ab", buffering=0)
logf.write(b"\n===== serial agent attached %s =====\n" % TTY.encode())
cmdf = open(CMD, "a+")
cmdf.seek(0, os.SEEK_END)
cmd_pos = cmdf.tell()

if os.path.exists(STOP):
    os.unlink(STOP)


def read_some():
    n = ser.in_waiting
    if n:
        data = ser.read(n)
        logf.write(data)
        return data
    return b""


def pump(seconds):
    end = time.time() + seconds
    while time.time() < end:
        read_some()
        time.sleep(0.02)


def note_tx(data):
    if data:
        logf.write(b"\n[tx] " + data + b"\n")


def send(text):
    payload = text.encode() + b"\r"
    note_tx(payload)
    ser.write(payload)
    ser.flush()


while not os.path.exists(STOP):
    read_some()

    cmdf.seek(cmd_pos)
    new = cmdf.read()
    if new:
        cmd_pos += len(new.encode())
        for line in new.splitlines():
            line = line.strip()
            if not line:
                continue
            logf.write(b"\n--- [agent] >>> %s\n" % line.encode())
            if line.upper().startswith("@INTERRUPT"):
                dur = float(line.split()[1]) if len(line.split()) > 1 else 20.0
                end = time.time() + dur
                while time.time() < end:
                    note_tx(b"<CR>")
                    ser.write(b"\r")
                    ser.flush()
                    pump(0.25)
                logf.write(b"\n--- [agent] interrupt window closed\n")
            elif line.upper().startswith("@WAIT"):
                pump(float(line.split()[1]))
            elif line.upper().startswith("@REBOOT"):
                logf.write(b"\n--- [agent] reboot marker\n")
            else:
                send(line)
                pump(1.0)
    time.sleep(0.05)

logf.write(b"\n===== serial agent detached =====\n")
ser.close()

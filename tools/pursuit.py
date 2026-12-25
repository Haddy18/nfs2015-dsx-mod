#!/usr/bin/env python3
"""Read the NFS 2015 pursuit state and print it.

The state is the byte at +0x08 of CopAudioInterfaceEntityData (vtable
0x142277D18): 2 in free roam, 3 while a police pursuit is active.
The block that holds this object is found through the module pool table at
0x140000000 + 0x2AD3278 (entry 7 = block 0x11c3c34b0, object at +0x8030).
If the layout changed, every pool block is scanned for the vtable.
"""
import argparse
import os
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.probe import Proc

BASE = 0x140000000
POOL_TABLE = 0x2AD3278
POOL_ENTRIES = 48
COP_AUDIO_ENTRY = 7
COP_AUDIO_OFF = 0x8030
COP_AUDIO_VTABLE = 0x142277D18
TRIO_OFFS = (0x152B8, 0x15338, 0x15358)   # band state bytes: 3 persecution, 2 safe zone


def _entry(p, i):
    b = p.read(BASE + POOL_TABLE + i * 8, 8)
    if not b or len(b) < 8:
        return None
    v = struct.unpack("<Q", b)[0]
    return v if 0x10000 <= v <= 0x7FFFFFFFFFFF else None


def resolve(p):
    """Return (block, offset) of CopAudioInterfaceEntityData or (None, None).

    Entry 7 is the band block; it is checked first because the pool blocks
    are contiguous and a scan from entry 0 would match the same object.
    """
    block = _entry(p, COP_AUDIO_ENTRY)
    if block:
        b = p.read(block + COP_AUDIO_OFF, 8)
        if b and len(b) == 8 and struct.unpack("<Q", b)[0] == COP_AUDIO_VTABLE:
            return block, COP_AUDIO_OFF
    for i in range(POOL_ENTRIES):
        if i == COP_AUDIO_ENTRY:
            continue
        block = _entry(p, i)
        if not block:
            break
        b = p.read(block, 0x20000)
        if not b:
            continue
        needle = struct.pack("<Q", COP_AUDIO_VTABLE)
        pos = 0
        while True:
            k = b.find(needle, pos)
            if k < 0:
                break
            if k % 8 == 0 and k == COP_AUDIO_OFF:
                return block, k
            pos = k + 1
    return None, None


def trio(p, block):
    """State bytes of the three band entities (3 pursuit, 2 safe zone)."""
    out = []
    for off in TRIO_OFFS:
        b = p.read(block + off, 1)
        out.append(b[0] if b else None)
    return out


def state(p):
    """Return (obj, fields) or (obj_or_None, None) when unreadable."""
    block, off = resolve(p)
    if not block:
        return None, None
    obj = block + off
    b = p.read(obj, 0x10)
    if not b or len(b) < 0x10:
        return obj, None
    tr = trio(p, block)
    return obj, {
        "vt": struct.unpack_from("<Q", b, 0)[0],
        "State": b[8],
        "PursuitActive": 1 if b[8] == 3 else 0,
        "Trio": tr,
        "SafeZone": 1 if (b[8] == 3 and tr == [2, 2, 2]) else 0,
    }


def format_state(obj, st):
    ts = time.strftime("%H:%M:%S")
    if not st:
        return f"{ts} obj={hex(obj) if obj else None} no data"
    return (f"{ts} obj={hex(obj)} State={st['State']} PursuitActive={st['PursuitActive']} "
            f"Trio={st['Trio']} SafeZone={st['SafeZone']}")


def watch(p, secs=0.0, hz=2.0, once=False):
    t0 = time.time()
    while True:
        obj, st = state(p)
        print(format_state(obj, st), flush=True)
        if once or (secs and time.time() - t0 >= secs):
            break
        time.sleep(1.0 / hz)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--secs", type=float, default=0.0, help="stop after SECS seconds (0 = until Ctrl+C)")
    ap.add_argument("--hz", type=float, default=2.0, help="samples per second (default 2)")
    ap.add_argument("--once", action="store_true", help="print one sample and exit")
    args = ap.parse_args()
    p = Proc()
    print("pid", p.pid, "base", hex(p.base), flush=True)
    watch(p, secs=args.secs, hz=args.hz, once=args.once)


if __name__ == "__main__":
    main()

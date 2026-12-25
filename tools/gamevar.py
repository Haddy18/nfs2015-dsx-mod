#!/usr/bin/env python3
"""Find runtime descriptors for GameVar strings and inspect neighboring data."""
import struct
import sys
import pefile

sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from tools.probe import Proc

EXE = r"D:/Juegos/Need for Speed/NFS16.exe"

STRINGS = {
    "GameVarUserInPursuit": 0x38d420,
    "PursuitActive": 0x39d5c8,
    "ActivePursuitTime": 0x392f08,
    "GameVarPursuitTime": 0x38d3d8,
    "GameVarPursuitStartReason": 0x38d288,
    "PursuitTime": 0x380028,
}


def main():
    pe = pefile.PE(EXE, fast_load=True)
    ib = 0x140000000
    raw = open(EXE, "rb").read()
    ranges = [(s.PointerToRawData, s.PointerToRawData + s.SizeOfRawData, ib + s.VirtualAddress)
              for s in pe.sections if s.SizeOfRawData]

    def off_to_va(off):
        for a, b, va in ranges:
            if a <= off < b:
                return va + (off - a)
        raise ValueError(hex(off))

    p = Proc()
    targets = {k: off_to_va(v) for k, v in STRINGS.items()}
    print({k: hex(v) for k, v in targets.items()})

    def cstr(va):
        b = p.read(va, 80)
        if not b:
            return None
        s = b.split(b"\0")[0]
        if len(s) >= 3 and all(32 <= c < 127 for c in s):
            return s.decode("latin1")
        return None

    for name, t in targets.items():
        hits = p.scan_qword(t, writable=True)
        print("==", name, hex(t), "hits", len(hits))
        for h in hits[:20]:
            print("  at", hex(h))
            b = p.read(h - 0x30, 0x80)
            if not b:
                continue
            for j in range(0, len(b), 8):
                v = struct.unpack_from("<Q", b, j)[0]
                ss = cstr(v) if 0x140000000 <= v < 0x149000000 else None
                note = f'"{ss}"' if ss else ""
                print(f"    {h-0x30+j:x}: {v:016x} {note}")


if __name__ == "__main__":
    main()

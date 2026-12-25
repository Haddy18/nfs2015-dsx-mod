#!/usr/bin/env python3
"""Read-only memory probe for NFS 2015 (NFS16.exe), used to find the pursuit state."""
import ctypes
import sys
import struct
import time
from ctypes import wintypes as wt

import numpy as np

PROC_NAME = b"NFS16.exe"
k32 = ctypes.WinDLL("kernel32", use_last_error=True)

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
MEM_COMMIT = 0x1000
READABLE = (0x02 | 0x04 | 0x08 | 0x20 | 0x40 | 0x80)
WRITABLE = (0x04 | 0x08 | 0x40 | 0x80)
INVALID_HANDLE = ctypes.c_void_p(-1).value


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wt.DWORD),
        ("PartitionId", wt.WORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wt.DWORD),
        ("Protect", wt.DWORD),
        ("Type", wt.DWORD),
    ]


class PROCESSENTRY32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wt.DWORD),
        ("cntUsage", wt.DWORD),
        ("th32ProcessID", wt.DWORD),
        ("th32DefaultHeapID", ctypes.c_void_p),
        ("th32ModuleID", wt.DWORD),
        ("cntThreads", wt.DWORD),
        ("th32ParentProcessID", wt.DWORD),
        ("pcPriClassBase", wt.LONG),
        ("dwFlags", wt.DWORD),
        ("szExeFile", ctypes.c_char * 260),
    ]


k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
k32.OpenProcess.restype = wt.HANDLE
k32.CloseHandle.argtypes = [wt.HANDLE]
k32.CloseHandle.restype = wt.BOOL
k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                 ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
k32.ReadProcessMemory.restype = wt.BOOL
k32.VirtualQueryEx.argtypes = [wt.HANDLE, ctypes.c_void_p,
                               ctypes.POINTER(MEMORY_BASIC_INFORMATION), ctypes.c_size_t]
k32.VirtualQueryEx.restype = ctypes.c_size_t
k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
k32.Process32First.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
k32.Process32First.restype = wt.BOOL
k32.Process32Next.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32)]
k32.Process32Next.restype = wt.BOOL
k32.Module32First.argtypes = [wt.HANDLE, ctypes.c_void_p]
k32.Module32First.restype = wt.BOOL


def find_pid(name=PROC_NAME):
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if snap == INVALID_HANDLE:
        return None
    try:
        pe = PROCESSENTRY32()
        pe.dwSize = ctypes.sizeof(pe)
        ok = k32.Process32First(snap, ctypes.byref(pe))
        while ok:
            if pe.szExeFile.lower() == name.lower():
                return pe.th32ProcessID
            ok = k32.Process32Next(snap, ctypes.byref(pe))
    finally:
        k32.CloseHandle(snap)
    return None


class Proc:
    def __init__(self):
        pid = find_pid()
        if not pid:
            raise SystemExit("NFS16.exe is not running")
        self.pid = pid
        self.h = k32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
        if not self.h:
            raise SystemExit(f"OpenProcess failed: {ctypes.get_last_error()}")
        self.base = 0x140000000

    def read(self, addr, n):
        buf = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t(0)
        if not k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
            return None
        return buf.raw[:got.value]

    def u64(self, addr):
        b = self.read(addr, 8)
        return struct.unpack("<Q", b)[0] if b and len(b) == 8 else None

    def regions(self, writable=True, private_only=False, min_size=0):
        mbi = MEMORY_BASIC_INFORMATION()
        addr = 0x10000
        max_addr = 0x7FFFFFFFFFFF
        out = []
        while addr < max_addr:
            n = k32.VirtualQueryEx(self.h, ctypes.c_void_p(addr), ctypes.byref(mbi), ctypes.sizeof(mbi))
            if not n:
                addr += 0x1000
                continue
            base = mbi.BaseAddress or 0
            size = mbi.RegionSize
            prot = mbi.Protect & 0xFF
            ok = (mbi.State == MEM_COMMIT and prot in (0x04, 0x08, 0x40, 0x80)
                  if writable else mbi.State == MEM_COMMIT and bool(prot & READABLE) and prot != 0x01)
            if ok:
                if not private_only or mbi.Type == 0x20000:
                    if size >= min_size:
                        out.append((base, size, mbi.Protect, mbi.Type))
            addr = base + size if base else addr + 0x1000
            if addr <= 0:
                break
        return out

    def scan_qword(self, value, writable=True):
        needle = struct.pack("<Q", value)
        hits = []
        for base, size, _, _ in self.regions(writable=writable):
            if size > (1 << 30):
                continue
            chunk = 0x100000
            off = 0
            while off < size:
                n = min(chunk, size - off)
                b = self.read(base + off, n)
                if b:
                    start = 0
                    while True:
                        i = b.find(needle, start)
                        if i < 0:
                            break
                        if (i & 7) == 0:
                            hits.append(base + off + i)
                        start = i + 1
                off += n
        return hits


def dump(addr, n=0x100):
    p = Proc()
    b = p.read(addr, n)
    if not b:
        print("read failed")
        return
    for i in range(0, len(b), 16):
        row = b[i:i+16]
        vals = struct.unpack("<2Q", row.ljust(16, b"\0"))
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in row)
        print(f"{addr+i:016x}  " + " ".join(f"{v:016x}" for v in vals) + "  " + asc)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "info"
    p = Proc()
    if cmd == "info":
        print("pid", p.pid, "base", hex(p.base))
        for i, chain in enumerate([
            (0x2C431A0, 0x28, 0x468, 0x4F00),
            (0x2AFCB68, 0x28, 0x28, 0x468, 0x4F00),
        ]):
            ptr = p.base + chain[0]
            ok = True
            for off in chain[1:-1]:
                q = p.u64(ptr)
                if not q:
                    ok = False
                    break
                ptr = q + off
            q = p.u64(ptr) if ok else None
            e = (q + chain[-1]) if q else None
            b = p.read(e - 0x80, 0x320) if e else None
            if b:
                idle, redline = struct.unpack_from("<2f", b, 0)
                gear = struct.unpack_from("<I", b, 0x64)[0]
                rpm = struct.unpack_from("<f", b, 0x80)[0]
                speed = struct.unpack_from("<f", b, 0x100)[0]
                print(i, "engine", hex(e), "idle", idle, "redline", redline, "rpm", rpm, "speed", speed, "gear", gear)
            else:
                print(i, "no car")
        for va in (0x143037368, 0x14300e5b0):
            print("qword", hex(va), "=", hex(p.u64(va) or 0))
            dump(va, 0x60)
    elif cmd == "dump":
        addr = int(sys.argv[2], 0)
        n = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0x100
        dump(addr, n)
    elif cmd == "scan":
        val = int(sys.argv[2], 0)
        hits = p.scan_qword(val)
        print(len(hits), "hits")
        for h in hits[:40]:
            print(hex(h))
    elif cmd == "police":
        try:
            from tools import pursuit
        except ImportError:
            import pursuit
        secs = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
        pursuit.watch(p, secs=secs)


if __name__ == "__main__":
    main()

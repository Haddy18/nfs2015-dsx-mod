#!/usr/bin/env python3
"""Capture/diff snapshots of small writable memory regions of NFS16.exe."""
import os
import pickle
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.probe import Proc

WORK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "work")
os.makedirs(WORK, exist_ok=True)


def capture(name, max_region=1 << 20, min_region=4096):
    p = Proc()
    t = time.time()
    regs = [r for r in p.regions(writable=True)
            if min_region <= r[1] <= max_region and r[3] in (0x20000, 0x40000, 0x1000000)]
    # skip module metadata-like huge shared image region? keep module writable (type 0x1000000)
    data = []
    for base, size, prot, typ in regs:
        b = p.read(base, size)
        if b:
            data.append((base, b))
    out = os.path.join(WORK, name + ".pkl")
    with open(out, "wb") as f:
        pickle.dump(data, f, protocol=4)
    print(f"saved {name}: {len(data)} regions, {sum(len(b) for _, b in data)/1048576:.0f} MB in {time.time()-t:.1f}s -> {out}")


def diff(a_name, b_name, out_name):
    with open(os.path.join(WORK, a_name + ".pkl"), "rb") as f:
        a = dict(pickle.load(f))
    with open(os.path.join(WORK, b_name + ".pkl"), "rb") as f:
        b = dict(pickle.load(f))
    # store addresses where 4-byte aligned words differ and are stable-ish
    import numpy as np
    res = {}
    common = 0
    for base, ba in a.items():
        bb = b.get(base)
        if bb is None or len(bb) != len(ba):
            continue
        common += 1
        n = len(ba) // 4
        if not n:
            continue
        va = np.frombuffer(ba[:n*4], dtype=np.uint32)
        vb = np.frombuffer(bb[:n*4], dtype=np.uint32)
        idx = np.nonzero(va != vb)[0]
        if len(idx):
            # keep only reasonable count per region
            res[base] = (idx.astype(np.uint32), va[idx], vb[idx])
    out = os.path.join(WORK, out_name + ".pkl")
    with open(out, "wb") as f:
        pickle.dump(res, f, protocol=4)
    total = sum(len(v[0]) for v in res.values())
    print(f"diff {a_name} vs {b_name}: {common} regions common, {total} differing words -> {out}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "cap":
        capture(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1 << 20)
    elif cmd == "diff":
        diff(sys.argv[2], sys.argv[3], sys.argv[4])

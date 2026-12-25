#!/usr/bin/env python3
"""Read-only watcher for the NFS 2015 pursuit state and the cooldown.

Watches, for byte changes with a timestamp:

  * every writable region of the game module (0x140000000..0x144000000);
  * every entity pool block of the world (clusters of the pool table at
    0x140000000 + 0x2AD3278), skipping spans over 4 MB (mostly noise).

Each region gets its own tag ("m<base>" or "s<k>"), so offsets never mix.
Every change is logged (no region is skipped); a tick that is impossible
(> 40000 changed bytes in one region) is logged as TRUNC with a count.
It also polls the CopAudioInterfaceEntityData state byte (2 = free roam,
3 = pursuit) and prints a per-second summary ("SEC ...").
"""
import argparse
import collections
import os
import struct
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.probe import Proc
from tools import pursuit

MOD_LO = 0x140000000
MOD_HI = 0x144000000
POOL_MAX_SPAN = 4 * 1024 * 1024
UI_TEMPLATE = 0x281279B0
MAX_PER_TICK = 40000


def get_spans(p):
    ents = []
    for i in range(pursuit.POOL_ENTRIES):
        v = pursuit._entry(p, i)
        if not v:
            break
        ents.append(v)
    if not ents:
        return []
    clusters = []
    for v in ents:
        if clusters and v - clusters[-1][-1] <= 0x900:
            clusters[-1].append(v)
        else:
            clusters.append([v])
    clusters.sort(key=lambda cl: cl[0])
    spans = []
    for ci, cl in enumerate(clusters):
        start = cl[0]
        end = clusters[ci + 1][0] if ci + 1 < len(clusters) else cl[-1] + 0x20000
        if end <= start:
            end = start + 0x20000
        spans.append((start, end - start))
    return spans


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--secs", type=float, default=600.0)
    ap.add_argument("--hz", type=float, default=4.0)
    ap.add_argument("--out", default="watch_pursuit.log")
    ap.add_argument("--stop-after-end", type=float, default=0.0,
                    help="stop N seconds after the first STATE 3->2 (0 = never)")
    args = ap.parse_args()

    p = Proc()
    out = open(args.out, "w", buffering=1)
    t0 = time.time()

    def log(s):
        line = "%s t=%7.2f %s" % (time.strftime("%H:%M:%S"), time.time() - t0, s)
        out.write(line + "\n")
        print(line, flush=True)

    log("waiting for world (pid %d)" % p.pid)
    spans = []
    while True:
        spans = get_spans(p)
        if spans:
            break
        time.sleep(1.0)

    regs = []
    for base, size, prot, typ in p.regions(writable=True):
        if MOD_LO <= base < MOD_HI:
            regs.append((base, size, "m%x" % base))
    pool_spans = []
    for k, (base, size) in enumerate(spans):
        if size <= POOL_MAX_SPAN:
            pool_spans.append((base, size, "s%d" % k))
        else:
            log("skip huge pool span s%d base=%x size=%x" % (k, base, size))
    total = sum(sz for _, sz, _ in regs) + sum(sz for _, sz, _ in pool_spans)
    log("watching %d module regions + %d pool spans, %x bytes" % (len(regs), len(pool_spans), total))

    block, off = pursuit.resolve(p)
    obj = (block + off) if block else None
    st_tag = st_idx = None
    if obj:
        for base, size, tag in regs + pool_spans:
            if base <= obj < base + size:
                st_tag = tag
                st_idx = obj - base + 8
                break
        log("obj=%x state in %s+0x%x" % (obj, st_tag, (st_idx or 0)))

    def snap(all_regs):
        arrs = []
        for base, size, tag in all_regs:
            b = p.read(base, size)
            arrs.append(np.frombuffer(b, dtype=np.uint8) if b and len(b) == size else None)
        return arrs

    all_regs = regs + pool_spans
    prev = snap(all_regs)
    if any(a is None for a in prev):
        raise SystemExit("cannot read all regions")
    prev_state = None
    if st_tag is not None:
        for ri, (base, size, tag) in enumerate(all_regs):
            if tag == st_tag:
                prev_state = int(prev[ri][st_idx])
    last_ui = None
    log("initial State=%s" % prev_state)
    delay = 1.0 / max(0.5, args.hz)
    sec_bin = int(time.time() - t0)
    sec_cnt = collections.Counter()
    saw_pursuit = False
    end_at = None

    while time.time() - t0 < args.secs:
        cur = snap(all_regs)
        if any(a is None for a in cur):
            time.sleep(0.1)
            cur = snap(all_regs)
            if any(a is None for a in cur):
                continue
        for ri, (base, size, tag) in enumerate(all_regs):
            a = prev[ri]
            b = cur[ri]
            if np.array_equal(a, b):
                continue
            idx = np.nonzero(a != b)[0]
            n = len(idx)
            sec_cnt[tag] += n
            if n > MAX_PER_TICK:
                log("TRUNC %s n=%d" % (tag, n))
                idx = idx[:MAX_PER_TICK]
            groups = []
            for i in idx:
                i = int(i)
                if groups and i == groups[-1][1] + 1:
                    groups[-1][1] = i
                else:
                    groups.append([i, i])
            for first, last in groups:
                old = a[first:last + 1]
                new = b[first:last + 1]
                if first == last:
                    log("chg %s+0x%05x %02x->%02x" % (tag, first, old[0], new[0]))
                elif last - first < 8:
                    log("chg %s+0x%05x..+0x%05x old=%s new=%s" % (
                        tag, first, last, old.tobytes().hex(), new.tobytes().hex()))
                else:
                    log("chg %s+0x%05x..+0x%05x (len %d) old=%s... new=%s..." % (
                        tag, first, last, last - first + 1,
                        old[:8].tobytes().hex(), new[:8].tobytes().hex()))
        prev = cur

        if st_tag is not None:
            for ri, (base, size, tag) in enumerate(all_regs):
                if tag == st_tag:
                    st = int(cur[ri][st_idx])
                    if st != prev_state:
                        log("STATE %s->%s" % (prev_state, st))
                        if st == 3:
                            saw_pursuit = True
                        if saw_pursuit and st == 2 and end_at is None:
                            end_at = time.time()
                        prev_state = st
        if end_at is not None and args.stop_after_end > 0 and time.time() - end_at >= args.stop_after_end:
            log("pursuit ended, stopping")
            break

        now_bin = int(time.time() - t0)
        if now_bin != sec_bin:
            summary = " ".join("%s:%d" % (k, v) for k, v in sorted(sec_cnt.items()))
            log("SEC %d chg=[%s]" % (sec_bin, summary))
            sec_cnt.clear()
            sec_bin = now_bin

        uib = p.read(UI_TEMPLATE, 0x3b)
        if uib and len(uib) >= 0x3b:
            ui = (uib[0x38], uib[0x39], uib[0x3a], round(struct.unpack_from("<f", uib, 0x34)[0], 1))
            if ui != last_ui:
                last_ui = ui
                log("template active=%d canSurrender=%d IsInCooldown=%d TimeBeingChased=%.1f" % ui)

        time.sleep(delay)

    log("done")
    out.close()


if __name__ == "__main__":
    main()

# Warm-engine latency per image (what a running service sees), 5 runs each.
import time, glob, fansa_ocr as F
F.engine(); out = []
for p in sorted(glob.glob('samples/*.png')):
    F.ocr(p); t = []
    for _ in range(5): s = time.perf_counter(); F.ocr(p); t.append((time.perf_counter() - s) * 1000)
    t.sort(); out.append(t[2]); print(p, 'median', round(t[2]), 'ms')
out.sort(); print('BENCH median', round(out[len(out)//2]), 'ms  max', round(out[-1]), 'ms')

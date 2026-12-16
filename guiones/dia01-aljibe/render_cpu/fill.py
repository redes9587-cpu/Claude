"""fill.py SRC DST N : DST gets 0001..N.jpg; each missing frame points to the latest rendered one before it."""
import os, sys
src, dst, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
os.makedirs(dst, exist_ok=True)
for f in os.listdir(dst): os.remove(os.path.join(dst, f))
last = None; dup = 0
for i in range(1, n + 1):
    p = os.path.join(src, f"{i:04d}.jpg")
    if os.path.exists(p) and os.path.getsize(p) > 0: last = p
    else: dup += 1
    if last is None:
        continue
    os.symlink(last, os.path.join(dst, f"{i:04d}.jpg"))
print(f"{n} frames, {dup} filled from the previous one")

"""Puts a freshly lit part into a picture that is already there, with a soft edge."""
import sys, numpy as np, cv2
from mix import load, RAW
for name in sys.argv[2:]:
    A, m = load(name); B, _ = load(name + "_patch"); h, w = A["a"].shape; x0, y0, x1, y1 = (float(v) for v in sys.argv[1].split(",")); k = np.zeros((h, w), np.float32); e = 14; k[int(y0 * h) + e:int(y1 * h) - e, int(x0 * w) + e:int(x1 * w) - e] = 1; k = cv2.GaussianBlur(k, (0, 0), 4)
    for q in A: v = k if A[q].ndim == 2 else k[..., None]; A[q] = np.where(k > .5, B[q], A[q]) if q == "z" else A[q] * (1 - v) + B[q] * v
    np.savez(f"{RAW}/{name}.npz", **{q: v.astype(np.float16 if q != "z" else np.float32) for q, v in A.items()}); print("patched", name)

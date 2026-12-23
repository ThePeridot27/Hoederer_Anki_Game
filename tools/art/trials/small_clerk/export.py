"""Render every frame once and pack them into one picture. export.py size out.webp out.json"""
import sys, json, time
from anim import *
if __name__ == '__main__':
    t0 = time.time(); size = int(sys.argv[1]); F_ = clips()
    cutf = list(range(0, 15)) + list(range(16, 36, 2)); bl = ((20, .45), (22, .05), (24, .05), (26, .5)); n = len(cutf)
    plan = [('idle', i, 1.) for i in range(0, 72, 2)] + [('idle2', i, 1.) for i in range(0, 72, 2)] + [('A', i, 1.) for i in cutf] + [('B', i, 1.) for i in cutf] + [(k, i, o) for k in ('idle', 'idle2') for i, o in bl]
    R_ = run([(n_, i, *F_[n_][i], size, o, 4) for n_, i, o in plan]); I = [r[2] for r in R_]
    bb = []
    for im in I: a = im[..., 3] > 0; ys, xs = np.flatnonzero(a.any(1)), np.flatnonzero(a.any(0)); bb.append((xs[0], ys[0], xs[-1] + 1, ys[-1] + 1))
    X0, Y0, X1, Y1 = (f([b[k] for b in bb]) for k, f in enumerate((min, min, max, max))); at = []; WMAX = 4000; x = y = row = 0
    for b in bb:
        w, h = b[2] - b[0], b[3] - b[1]
        if x + w > WMAX: x, y, row = 0, y + row + 2, 0
        at.append([int(v) for v in (x, y, w, h, b[0] - X0, b[1] - Y0)]); x += w + 2; row = max(row, h)
    sheet = np.zeros((y + row, WMAX, 4), np.uint8)
    for im, b, p in zip(I, bb, at):
        im = im[b[1]:b[3], b[0]:b[2]]; al = im[..., 3:].astype(F) / 255; sheet[p[1]:p[1] + p[3], p[0]:p[0] + p[2]] = np.dstack([np.clip(im[..., :3] / np.maximum(al, 1e-3), 0, 255), im[..., 3]]).astype(np.uint8)
    from PIL import Image; Image.fromarray(sheet, 'RGBA').save(sys.argv[2], quality=90, method=4, alpha_quality=95); k = size / VIEW[2]
    json.dump(dict(w=int(X1 - X0), h=int(Y1 - Y0), foot=round(float(size / 2 + VIEW[1] * k - Y0), 1), mid=round(float((0 - VIEW[0]) * k + size / 2 - X0), 1), idle=[0, 36], A=72, B=72 + n, blink=[72 + 2 * n, 76 + 2 * n], cut=cutf, at=at), open(sys.argv[3], 'w'))
    print(len(I), 'frames, sheet', sheet.shape, os.path.getsize(sys.argv[2]) // 1024, 'KB', round(time.time() - t0), 's')

"""He stands still, and nothing else does: breath, wind, a blink, the lantern. A loop."""
import sys, math, subprocess, os
import poster, fig
import head as hd
from ink import *

N, FPS = 120, 24
S = math.sin


def ramp(x, a, b, p=1.):
    return np.clip((x - a) / (b - a), 0, 1) ** p


def bends(t):
    w = 2 * math.pi * t
    br = .5 - .5 * math.cos(w)                 # one breath in the loop

    def body(q):
        up = 1 - ramp(q[:, 1], 1250, 2350)
        return q + np.c_[(q[:, 0] - 1760) * .004 * br * up, -9 * br * up]

    def about(q, c, deg):
        a = math.radians(deg)
        d = q - np.array(c)
        return np.c_[d[:, 0] * math.cos(a) - d[:, 1] * S(a), d[:, 0] * S(a) + d[:, 1] * math.cos(a)] + np.array(c)

    def head(q):
        return about(body(q), (1760, 980), .55 * S(w - .5))

    def hair(q):
        f = ramp(q[:, 1], 420, 900, 1.6) * (.55 + .9 * ramp(q[:, 0], 1650, 2020))
        ph = 2 * w - q[:, 1] / 150 - q[:, 0] / 420
        return q + np.c_[f * (13 * np.sin(ph) + 7 * np.sin(3 * w - q[:, 1] / 90)), f * 5 * np.sin(ph + 1.1)]

    def arm(q):
        return about(body(q), (1400, 1230), -.55 * br)

    def lamp(q):
        c = arm(np.array([[602., 1420.]]))[0]
        return about(arm(q), c, 2.1 * S(w + .7) + .5 * S(3 * w))

    def flying(q):
        q = body(q)
        f = ramp(q[:, 0], 2030, 3400, 1.15)
        return q + np.c_[f * 16 * np.sin(w - q[:, 0] / 300), f * (74 * np.sin(2 * w - q[:, 0] / 250) + 30 * np.sin(w - q[:, 0] / 420 + 1))]

    def hanging(q):
        q = body(q)
        f = ramp(q[:, 1], 1250, 2350, 1.6)
        return q + np.c_[f * (30 * np.sin(w - q[:, 1] / 420) + 9 * np.sin(3 * w - q[:, 1] / 200)), f * 5 * np.sin(2 * w)]

    def skirt(q):
        q = body(q)
        f = ramp(q[:, 1], 2050, 3650, 1.7)
        side = .5 + .9 * ramp(q[:, 0], 1700, 3100)
        ph = w - q[:, 1] / 520 - q[:, 0] / 700
        return q + np.c_[f * side * (30 * np.sin(ph) + 13 * np.sin(2 * w - q[:, 0] / 260)), f * side * 17 * np.sin(2 * w - q[:, 0] / 210)]

    def mantle(q):
        q = body(q)
        f = ramp(q[:, 1], 1230, 1800, 1.4) * (.6 + .8 * ramp(q[:, 0], 2050, 2700))
        return q + np.c_[f * 9 * np.sin(w - q[:, 0] / 330), f * 13 * np.sin(2 * w - q[:, 0] / 190)]

    def brush(q):
        f = ramp(-q[:, 0], -1650, -420, 1.3)
        return q + np.c_[f * 30 * np.sin(w + .6 + q[:, 1] / 900), f * 46 * np.sin(w - 1.0 + (1700 - q[:, 0]) / 900 * -1)]

    b = {k: body for k in ('torso', 'belt', 'chest', 'cross_strap', 'half_belt', 'near_arm', 'armband', 'book', 'near_hand', 'fleece')}
    b.update(head=head, hair=hair, far_arm=arm, far_hand=arm, lantern=lamp, scarf_back=flying, scarf_front=hanging, back_panel=skirt, panels=skirt, mantle=mantle, tail=brush)
    return b


def lids(t):
    """Two blinks, the second a quick double."""
    o = 1.
    for c, d in ((.30, .020), (.72, .018), (.775, .018)):
        u = abs(t - c) / d
        if u < 1.7:
            o = min(o, np.clip((u - .45) / 1.1, 0, 1))
    return float(o)


def frame(i, k, bg):
    t = i / N
    w = 2 * math.pi * t
    hd.OPEN = lids(t)
    fig.FLAME[:] = [1 + .10 * S(3 * w) + .06 * S(7 * w + 1), 7 * S(2 * w + .5) + 4 * S(5 * w)]
    fig.SLIP = lambda n: (14 * S(w + n * 1.3), 26 * S(w + n * 2.1), 5 * S(w + n * .9 + 1))
    pg = Page(poster.W, poster.H, k)
    fig.draw(pg, bends=bends(t))
    out = Page(poster.W, poster.H, k)
    out.rgb = bg.rgb.copy()
    out.a[:] = 1
    poster.finish(pg, out, t, 1 + .05 * S(3 * w) + .035 * S(7 * w + 1))
    return out


if __name__ == '__main__':
    part, parts, k, folder = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    only = [int(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 else range(part, N, parts)
    cv2.setNumThreads(1)
    poster.MOVING = True
    os.makedirs(folder, exist_ok=True)
    bg = poster.page(k)
    poster.under(bg)
    poster.print_marks(bg)
    bg.a[:] = 1
    for i in only:
        frame(i, k, bg).save(f'{folder}/{i:03d}.jpg', q=96)

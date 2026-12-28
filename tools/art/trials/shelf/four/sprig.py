"""The sprig on a three-star card in the garden: a real twig, modelled and lit, tied with red thread. python sprig.py, then it stands in page/art/sprig.webp."""
import random, sys
from theme import *; from plants import *
from kit import tube
def main():
    start(); r = random.Random(7); P = Plant(); at = lambda t: np.array((.045 * math.sin(t * 2.4) - .010, .0, .02 + .60 * t))  # noqa: E731
    P.stalk([at(i / 12) for i in range(13)], .0075, G_("bark"), .35, 9); lf = leafmat("bay", "#4a6a2c", vein=.5, thin=.30, rough=.55); l2 = leafmat("bay2", "#5f8036", vein=.5, thin=.34, rough=.58)
    for i, (t, a, L) in enumerate(((.26, 64, .150), (.31, -58, .165), (.41, 52, .175), (.47, -62, .180), (.57, 58, .175), (.63, -50, .170), (.72, 50, .155), (.78, -52, .145), (.87, 40, .125), (.92, -38, .115), (1.0, 6, .120))):
        a = math.radians(a + r.uniform(-7, 7)); p = at(t); d = (math.sin(a), r.uniform(-.35, .10), math.cos(a) * .95); q = p + np.array(d) * .014; P.stalk([p, q], .0022, G_("stem"), 1, 5); P.leaf(q, d, L, L * .27, l2 if i % 3 == 0 or i > 7 else lf, .16, .30, up=(0, -1, .15), n=14, shape="lance", wave=.16)
    for t, s in ((.36, 1), (.52, -1), (.675, 1)):  # three berries: as many as stars
        p = at(t); f = p + np.array((s * .040, -.055, -.012)); P.stalk([p, (p + f) / 2 + np.array((0, -.01, .012)), f], .0018, G_("stem"), 1, 5); P.ball(f, .0195, plain_berry(), 1.0, 26, 18)
    P.put((0, 0, 0)); red = K.plain("thread", "#a3231a", .7, vary=.2, scale=90)
    for k in range(4): z = .095 + .0105 * k; c = at((z - .02) / .60); A = np.linspace(0, 2 * math.pi, 26); tube([(c[0] + .0125 * math.cos(a), .0125 * math.sin(a), z + .0035 * math.sin(a + k)) for a in A], .0052, red, 8)
    c = at(.16); tube([(c[0], -.014, .115), (c[0] - .045, -.03, .135), (c[0] - .075, -.028, .105), (c[0] - .035, -.024, .098), (c[0], -.018, .113)], .0042, red, 8); tube([(c[0], -.014, .115), (c[0] + .045, -.03, .138), (c[0] + .078, -.028, .110), (c[0] + .035, -.024, .100), (c[0], -.018, .113)], .0042, red, 8); tube([(c[0], -.016, .112), (c[0] - .022, -.024, .06), (c[0] - .040, -.022, .015)], .0040, red, 8); tube([(c[0], -.016, .112), (c[0] + .028, -.024, .07), (c[0] + .060, -.022, .035)], .0040, red, 8)
    sun((-.45, -.75, .75), 2.6, (1, .93, .82), 6, "key"); hide(area((.9, -1.2, .4), (0, 0, .35), 5, (.80, .90, 1), 1.0, 1.0, "key")); hide(area((.1, .9, .8), (0, 0, .4), 9, (1, .92, .70), .8, .8, "key"))
    shoot("sprig", (0, -2.6, .335), (0, 0, .335), 12.6, ["key"], size=(420, 600), samples=128, world=(.16, .16, .16), world_group="key", clear=True)
def plain_berry(): return K.plain("berry", "#b01d12", .25, vary=.25, scale=40)
main()
from mix import load, agx; import cv2; from PIL import Image  # noqa: E402
L, m = load("sprig"); a = np.clip(L["a"], 0, 1).astype(np.float32); c = np.zeros_like(L["key"], np.float32); k = a > .02; c[k] = L["key"][k] / a[k][:, None]; im = agx(c, .92, 1.08, 1.10); Image.fromarray((np.dstack([im, a]) * 255 + .5).clip(0, 255).astype(np.uint8)).save("page/art/sprig.webp", quality=90, method=6); Image.alpha_composite(Image.new("RGBA", (420, 600), (236, 229, 203, 255)), Image.open("page/art/sprig.webp").convert("RGBA")).convert("RGB").save("out/sprig.png")

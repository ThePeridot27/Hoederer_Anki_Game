import sys, numpy as np, cv2
from mix import load, agx, glare
from hours import HOURS, QUARTERS, EXPOSE
import skies
def view(name, hour, ex=None):
    L, m = load(f"road_{name}_patch"); h, w = L["a"].shape; y0, y1, x0, x1 = int(skies.Y0 * h) + 1, int(skies.Y1 * h) - 1, int(skies.X0 * w) + 1, int(skies.X1 * w) - 1; C = lambda q: L[q][y0:y1, x0:x1].astype(np.float32); o = HOURS[name][hour]  # noqa: E731
    v = lambda q: np.array(q, np.float32); c = C("amb") * v(o["amb"]) + C("sun") * v(o["sun"]) + C("lamps") * o["lamps"]; a = np.clip(C("a"), 0, 1)[..., None]; z = np.where(C("a") > .5, C("z"), 0); hh, ww = z.shape; f = (1 - np.exp(-np.clip(z - 12, 0, None) * o["haze"] / 100))[..., None]; c = c * (1 - f) + v(o["fog"]) * f * a; s = cv2.resize(skies.make(o["sky"]), (ww, hh)); hz = np.clip(o["haze"] / 4, 0, .8); s = s * (1 - hz) + v(o["fog"]) * hz
    q = next(i for i, l in enumerate(QUARTERS) if name in l); return agx(glare(c + s * (1 - a), .08), ex or EXPOSE[q], sat=1.22, power=1.18)
if __name__ == "__main__":
    names = sys.argv[1:]; W_ = 460; R = []
    for n in names: R.append(np.hstack([cv2.resize(view(n, i), (W_, int(W_ * .757)), interpolation=cv2.INTER_AREA if False else cv2.INTER_CUBIC) for i in range(3)]))
    cv2.imwrite("out/road.jpg", (np.vstack(R)[..., ::-1] * 255).clip(0, 255).astype(np.uint8), [1, 90])

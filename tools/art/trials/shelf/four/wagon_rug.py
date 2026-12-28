from theme import *
from kit import fbm
def rug(at, w, l):
    n, k = 120, 380; U, V = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, k)); hx = lambda h: np.array(K.hexc(h))  # noqa: E731
    d = np.maximum(np.abs(U) * w / 2 - w / 2, np.abs(V) * l / 2 - l / 2) * -1; C = np.ones((k, n, 3)) * hx("#7a2420"); C[d < .13] = hx("#2c3a50"); C[(d < .145) & (d > .125)] = hx("#c8aa68"); C[d < .035] = hx("#c8aa68")
    a = np.abs(((V * l / 2) / .36 + .5) % 1 - .5) + np.abs(U) * w / 2 / .42; C[(a < .40) & (d > .15)] = hx("#c8aa68"); C[(a < .33) & (d > .15)] = hx("#2c3a50"); C[(a < .16) & (d > .15)] = hx("#a8482c"); z = ((U * w / 2 / .05) % 1 < .5) & (d < .11) & (d > .06) & (((V * l / 2) / .08) % 1 < .6); C[z] = hx("#a8482c")
    C = C * (.62 + .55 * fbm(U * 5, V * 14, 4, 3))[..., None]; K.mesh("rug", np.stack([at[0] + U * w / 2, at[1] + V * l / 2, at[2] + .006 + .006 * fbm(U * 3, V * 8, 3, 5)], -1).reshape(-1, 3), K.grid_faces(n, k), K.painted("rug", .97, 240, .7), np.clip(C, .003, 1).reshape(-1, 3))

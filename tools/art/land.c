/* The land on the campaign map: heights, worn by running water, and the pen strokes that follow its slopes.
 *
 *   land NX NY STEP masks.f32 height.f32 ink.f32 K
 *
 * masks.f32 holds four NX x NY float maps, one after the other: where mountains stand (0..1), where the ground must be
 * flat (0 = flat .. 1 = free), where the river runs (distance from its middle, in map units), and a seed offset (unused).
 * STEP is samples per map unit. height.f32 is written in map units; ink.f32 (K times finer) is the darkness of the pen.
 * Built and called by campaign.py; not part of the add-on.
 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint32_t rs = 2463534242u;
static float rnd(void) { rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; return (rs >> 8) / 16777216.0f; }
static uint32_t hash(int x, int y) { uint32_t h = (uint32_t)x * 374761393u + (uint32_t)y * 668265263u; h = (h ^ (h >> 13)) * 1274126177u; return h ^ (h >> 16); }
static float grad(int ix, int iy, float x, float y) { float a = (hash(ix, iy) & 1023) * (6.2831853f / 1024); return cosf(a) * x + sinf(a) * y; }
static float fade(float t) { return t * t * t * (t * (t * 6 - 15) + 10); }
static float perlin(float x, float y) {
  int ix = (int)floorf(x), iy = (int)floorf(y); float fx = x - ix, fy = y - iy, u = fade(fx), v = fade(fy);
  float a = grad(ix, iy, fx, fy), b = grad(ix + 1, iy, fx - 1, fy), c = grad(ix, iy + 1, fx, fy - 1), d = grad(ix + 1, iy + 1, fx - 1, fy - 1);
  return 1.41f * ((a + (b - a) * u) + ((c + (d - c) * u) - (a + (b - a) * u)) * v);
}
static float fbm(float x, float y, int o) { float s = 0, a = 0.5f; for (int i = 0; i < o; i++) { s += a * perlin(x, y); x = x * 2.03f + 17.1f; y = y * 2.03f + 9.7f; a *= 0.5f; } return s; }
static float ridged(float x, float y, int o) { float s = 0, a = 0.55f, w = 1; for (int i = 0; i < o; i++) { float n = 1 - fabsf(perlin(x, y)) * 1.35f; if (n < 0) n = 0; n *= n * w; w = n * 1.6f; if (w > 1) w = 1; s += a * n; x = x * 2.07f + 31.4f; y = y * 2.07f + 11.9f; a *= 0.48f; } return s; }
static float smooth(float a, float b, float t) { t = (t - a) / (b - a); if (t < 0) t = 0; if (t > 1) t = 1; return t * t * (3 - 2 * t); }

static int NX, NY; static float *H;
static float at(const float *m, float x, float y) {
  if (x < 0) x = 0; if (y < 0) y = 0; if (x > NX - 1.001f) x = NX - 1.001f; if (y > NY - 1.001f) y = NY - 1.001f;
  int i = (int)x, j = (int)y; float u = x - i, v = y - j; const float *p = m + j * NX + i;
  return (p[0] * (1 - u) + p[1] * u) * (1 - v) + (p[NX] * (1 - u) + p[NX + 1] * u) * v;
}
static void slope(const float *m, float x, float y, float *gx, float *gy) { *gx = (at(m, x + 1, y) - at(m, x - 1, y)) * 0.5f; *gy = (at(m, x, y + 1) - at(m, x, y - 1)) * 0.5f; }

static void add(float x, float y, float amount, const float *freeg) { /* a brush of radius 2 */
  int ci = (int)(x + 0.5f), cj = (int)(y + 0.5f);
  static const float w[5] = { 0.06f, 0.24f, 0.4f, 0.24f, 0.06f };
  for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) { int a = ci + i, b = cj + j; if (a < 0 || b < 0 || a >= NX || b >= NY) continue; H[b * NX + a] += amount * w[i + 2] * w[j + 2] * freeg[b * NX + a]; }
}

int main(int argc, char **argv) {
  NX = atoi(argv[1]); NY = atoi(argv[2]); float S = atof(argv[3]); int K = atoi(argv[7]); size_t n = (size_t)NX * NY;
  float *m = malloc(n * 4 * 4); FILE *f = fopen(argv[4], "rb"); if (fread(m, 4, n * 4, f) != n * 4) return 1; fclose(f);
  float *mt = m, *freeg = m + n, *river = m + 2 * n; H = malloc(n * 4);
  for (int j = 0; j < NY; j++) for (int i = 0; i < NX; i++) {
    float x = i / S, y = j / S; size_t q = (size_t)j * NX + i;
    float wx = x + 26 * fbm(x * 0.011f, y * 0.011f, 3), wy = y + 26 * fbm(x * 0.011f + 40, y * 0.011f + 7, 3);
    float big = ridged(wx * 0.0125f + 3.3f, wy * 0.0125f + 1.7f, 6), mid = ridged(wx * 0.03f + 9, wy * 0.03f + 4, 4);
    float hills = 5.5f * smooth(-0.15f, 0.5f, fbm(x * 0.02f + 5, y * 0.02f + 8, 4)) + 1.4f * fbm(x * 0.07f, y * 0.07f, 3);
    float h = hills + mt[q] * (16 + 46 * big + 14 * mid * mt[q]);
    H[q] = h * freeg[q];
  }
  /* rain: each drop runs downhill, takes earth where it is fast and leaves it where it slows */
  int drops = (int)(n * 0.55);
  for (int d = 0; d < drops; d++) {
    float x = rnd() * (NX - 3) + 1, y = rnd() * (NY - 3) + 1, dx = 0, dy = 0, v = 1, water = 1, load = 0;
    if (at(mt, x, y) < 0.04f && (d & 3)) continue;
    for (int s = 0; s < 70; s++) {
      float gx, gy, h0 = at(H, x, y); slope(H, x, y, &gx, &gy);
      dx = dx * 0.08f - gx * 0.92f; dy = dy * 0.08f - gy * 0.92f; float l = sqrtf(dx * dx + dy * dy); if (l < 1e-5f) break; dx /= l; dy /= l;
      float nx = x + dx, ny = y + dy; if (nx < 1 || ny < 1 || nx > NX - 3 || ny > NY - 3) break;
      float dh = at(H, nx, ny) - h0, cap = fmaxf(-dh, 0.012f) * v * water * 5.0f;
      if (load > cap || dh > 0) { float give = dh > 0 ? fminf(dh, load) : (load - cap) * 0.28f; load -= give; add(x, y, give, freeg); }
      else { float take = fminf((cap - load) * 0.26f, -dh); load += take; add(x, y, -take, freeg); }
      v = sqrtf(fmaxf(0.01f, v * v - dh * 3.2f)); if (v > 5) v = 5; water *= 0.975f; x = nx; y = ny;
    }
  }
  for (size_t q = 0; q < n; q++) { if (H[q] < 0) H[q] = 0; float bank = smooth(3.0f, 12.0f, river[q]); H[q] = H[q] * bank - 1.5f * (1 - smooth(4.2f, 6.6f, river[q])); }
  /* one light smoothing, so that single drops don't leave pits */
  float *T = malloc(n * 4); memcpy(T, H, n * 4);
  for (int j = 1; j < NY - 1; j++) for (int i = 1; i < NX - 1; i++) { size_t q = (size_t)j * NX + i; H[q] = 0.4f * T[q] + 0.1f * (T[q - 1] + T[q + 1] + T[q - NX] + T[q + NX]) + 0.05f * (T[q - NX - 1] + T[q - NX + 1] + T[q + NX - 1] + T[q + NX + 1]); }
  f = fopen(argv[5], "wb"); fwrite(H, 4, n, f); fclose(f);

  /* hachures: strokes of the pen down every slope. Seeds of ink are smeared along the line of steepest descent; where it
   * is steep the strokes stand close, on gentle ground there are none. */
  int MX = NX * K, MY = NY * K; size_t mm = (size_t)MX * MY;
  float *seed = malloc(mm * 4), *ink = malloc(mm * 4), *B = malloc(n * 4);
  for (size_t q = 0; q < mm; q++) { float r = rnd(); seed[q] = r < 0.20f ? 1.0f : 0.0f; }
  memcpy(B, H, n * 4);
  for (int pass = 0; pass < 34; pass++) { memcpy(T, B, n * 4); for (int j = 1; j < NY - 1; j++) for (int i = 1; i < NX - 1; i++) { size_t q = (size_t)j * NX + i; B[q] = (T[q] * 4 + 2 * (T[q - 1] + T[q + 1] + T[q - NX] + T[q + NX]) + T[q - NX - 1] + T[q - NX + 1] + T[q + NX - 1] + T[q + NX + 1]) / 16; } }
#pragma omp parallel for schedule(dynamic, 16)
  for (int j = 0; j < MY; j++) for (int i = 0; i < MX; i++) {
    float x = (i + 0.5f) / K, y = (j + 0.5f) / K, gx, gy; slope(B, x, y, &gx, &gy);
    float st = sqrtf(gx * gx + gy * gy) * S, want = smooth(0.14f, 0.70f, st); /* rise over run */
    if (want < 0.01f) { ink[(size_t)j * MX + i] = 0; continue; }
    float sum = 0, wt = 0; int L = (int)(9.0f * S * K / 0.7f / 2);
    for (int dir = -1; dir <= 1; dir += 2) {
      float px = x, py = y;
      for (int s = 0; s < L; s++) {
        float ax, ay; slope(B, px, py, &ax, &ay); float l = sqrtf(ax * ax + ay * ay); if (l < 1e-5f) break;
        px += dir * ax / l * 0.7f / K; py += dir * ay / l * 0.7f / K;
        int a = (int)(px * K), b = (int)(py * K); if (a < 0 || b < 0 || a >= MX || b >= MY) break;
        float w = 1 - (float)s / L; sum += w * seed[(size_t)b * MX + a]; wt += w;
      }
    }
    float v = wt > 0 ? sum / wt : 0; /* about 0.20 on average, more along a stroke */
    float cutoff = 0.300f - 0.085f * want;
    ink[(size_t)j * MX + i] = smooth(cutoff, cutoff + 0.035f, v) * (0.35f + 0.65f * want);
  }
  f = fopen(argv[6], "wb"); fwrite(ink, 4, mm, f); fclose(f);
  return 0;
}

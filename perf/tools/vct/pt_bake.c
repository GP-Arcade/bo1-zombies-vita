/* pt_bake.c - offline Monte Carlo path tracing bake of a map's static light into lightmap-texel light (2026-12-12).
 *
 * A second gather pass beside vct_bake.c. It reads the same scene.bin (prep_scene.py), finds the same lightmap texels and
 * the same direct term D (it compiles vct_bake.c's own raster() and direct()), and writes the same output file, so
 * patch_zone.py, viz.py and every other consumer work unchanged. Only the gather differs:
 *
 *   vct_bake.c : bounce B and AO from 6 cones marched through a voxel volume (fast, approximate, no noise)
 *   pt_bake.c  : bounce B and AO from real rays traced against the triangles (slow, unbiased, noisy at low sample counts)
 *
 * What is estimated (same units and meaning as vct_bake.c's B, see VCT_FIXES.md section 3 and audit/t9_bounce_room.c):
 *   Every surface point y reflects  albedo * L(y)  where L(y) = D(y) + B(y) is its texel light. The bounce at a texel x is the
 *   cosine-weighted mean of what x sees over its hemisphere:
 *       B(x) = integral over H of  albedo * L(y(x, w)) * cos(theta) / pi  dw
 *   With directions drawn from the cosine distribution, pdf(w) = cos(theta) / pi, the cos/pi cancels and one sample is
 *   simply  albedo * L(y). L(y) itself contains B(y), so the estimator recurses: a path picks up albedo * D at its first hit,
 *   albedo^2 * D at its second, and so on. With PT_BOUNCES=1 only the first term is kept, which is exactly what VCT bakes.
 *
 *   AO(x) = 1 - (fraction of cosine-distributed rays from x that hit any geometry within aorange), the Monte Carlo
 *   reference the audit compares VCT's AO against. It reuses the first ray of every path, so it costs nothing extra.
 *
 * Noise: each texel's estimate has a standard error of roughly sigma / sqrt(N) for N samples, so 4x the samples halves the
 *   noise. First-bounce directions use a low-discrepancy sequence (R2, rotated per texel), which converges faster than
 *   plain random for the smooth bounce integrand; later bounces use random numbers. Paths past PT_RRSTART bounces are cut
 *   by Russian roulette (kept with probability q = albedo, weight divided by q), which stops long paths without bias.
 *
 * Output (same as vct_bake.c): per page  w h  float D[w*h*3]  float B[w*h*3]  u8 covered[w*h]  float AO[w*h].
 * Usage: pt_bake scene.bin out.bin [albedo=0.4] [maxdist=1500] [aorange=160]
 * Env:   PT_SPP=64          samples per texel (maximum when adaptive)
 *        PT_MINSPP=PT_SPP   adaptive sampling: stop a texel once it has PT_MINSPP samples and its relative standard
 *                           error is below PT_TOL (default 0.05); equal to PT_SPP (default) = fixed sample count
 *        PT_BOUNCES=3       path length; 1 = single bounce, the same quantity as vct_bake.c's B
 *        PT_RRSTART=2       first bounce at which Russian roulette may end a path
 *        PT_EPS=0.5         ray start offset along the normal, world units
 *        PT_SEED=1          random seed (change it to get an independent bake for noise measurements)
 *        PT_QMC=1           1 = low-discrepancy first-bounce directions (R2), 0 = plain random (to see the difference)
 *        PT_ERRMAP=file     also write per-texel standard error of B's luminance (float w*h per page) for inspection
 *        VCT_SPOT, VCT_SPOTCUT, VCT_TYPE_SCALE: as vct_bake.c (they shape the direct term D, which both bakers share)
 * Build: gcc -O3 -march=native -fopenmp -o pt_bake pt_bake.c -lm      (Windows: MSYS2/MinGW gcc, the same line)
 */
#define main vct_main
#include "vct_bake.c"
#undef main

/* ---------------------------------------------------------------- BVH over all scene triangles (occluders and emitters) */
typedef struct { float lo[3], hi[3]; int a, n; } Node;       /* n > 0: leaf with triangles [a, a+n); n == 0: children a, a+1 */
static Node *nodes; static int nnode;
static int *tidx;                                           /* triangle order used by the leaves */
static float *tv0, *te1, *te2;                              /* per ordered triangle: vertex 0 and the two edges (Moller-Trumbore) */
static float *cen, *tlo, *thi;

static void bounds(int a, int n, float *lo, float *hi, int useCentroid) {
    for (int c = 0; c < 3; c++) { lo[c] = 1e30f; hi[c] = -1e30f; }
    for (int i = a; i < a + n; i++) {
        int t = tidx[i];
        for (int c = 0; c < 3; c++) {
            float l = useCentroid ? cen[t * 3 + c] : tlo[t * 3 + c], h = useCentroid ? cen[t * 3 + c] : thi[t * 3 + c];
            if (l < lo[c]) lo[c] = l; if (h > hi[c]) hi[c] = h;
        }
    }
}
static float area3(const float *lo, const float *hi) {
    float d0 = hi[0] - lo[0], d1 = hi[1] - lo[1], d2 = hi[2] - lo[2]; if (d0 < 0) return 0;
    return 2 * (d0 * d1 + d1 * d2 + d2 * d0);
}
/* binned surface area heuristic: split where (area left * count left + area right * count right) is smallest */
#define NBIN 16
static void build(int ni, int a, int n) {
    Node *N = &nodes[ni]; bounds(a, n, N->lo, N->hi, 0);
    if (n <= 4) { N->a = a; N->n = n; return; }
    float clo[3], chi[3]; bounds(a, n, clo, chi, 1);
    float best = 1e30f; int bax = -1, bsplit = 0;
    for (int ax = 0; ax < 3; ax++) {
        float ext = chi[ax] - clo[ax]; if (ext < 1e-6f) continue;
        int cnt[NBIN] = {0}; float blo[NBIN][3], bhi[NBIN][3];
        for (int b = 0; b < NBIN; b++) for (int c = 0; c < 3; c++) { blo[b][c] = 1e30f; bhi[b][c] = -1e30f; }
        for (int i = a; i < a + n; i++) {
            int t = tidx[i]; int b = (int)((cen[t * 3 + ax] - clo[ax]) / ext * NBIN); if (b >= NBIN) b = NBIN - 1;
            cnt[b]++; for (int c = 0; c < 3; c++) { if (tlo[t * 3 + c] < blo[b][c]) blo[b][c] = tlo[t * 3 + c]; if (thi[t * 3 + c] > bhi[b][c]) bhi[b][c] = thi[t * 3 + c]; }
        }
        float lA[NBIN], rA[NBIN]; int lN[NBIN], rN[NBIN]; float lo[3] = {1e30f, 1e30f, 1e30f}, hi[3] = {-1e30f, -1e30f, -1e30f}; int s = 0;
        for (int b = 0; b < NBIN - 1; b++) { s += cnt[b]; for (int c = 0; c < 3; c++) { lo[c] = fminf(lo[c], blo[b][c]); hi[c] = fmaxf(hi[c], bhi[b][c]); } lA[b] = area3(lo, hi); lN[b] = s; }
        for (int c = 0; c < 3; c++) { lo[c] = 1e30f; hi[c] = -1e30f; } s = 0;
        for (int b = NBIN - 1; b > 0; b--) { s += cnt[b]; for (int c = 0; c < 3; c++) { lo[c] = fminf(lo[c], blo[b][c]); hi[c] = fmaxf(hi[c], bhi[b][c]); } rA[b - 1] = area3(lo, hi); rN[b - 1] = s; }
        for (int b = 0; b < NBIN - 1; b++) { if (!lN[b] || !rN[b]) continue; float cst = lA[b] * lN[b] + rA[b] * rN[b]; if (cst < best) { best = cst; bax = ax; bsplit = b; } }
    }
    int mid;
    if (bax < 0) mid = a + n / 2;                            /* all centroids equal: split the list in half */
    else {
        float ext = chi[bax] - clo[bax]; int i = a, j = a + n - 1;
        while (i <= j) {
            int t = tidx[i]; int b = (int)((cen[t * 3 + bax] - clo[bax]) / ext * NBIN); if (b >= NBIN) b = NBIN - 1;
            if (b <= bsplit) i++; else { int tmp = tidx[i]; tidx[i] = tidx[j]; tidx[j] = tmp; j--; }
        }
        mid = i; if (mid == a || mid == a + n) mid = a + n / 2;
    }
    int l = nnode; nnode += 2; N = &nodes[ni]; N->a = l; N->n = 0;
    build(l, a, mid - a); build(l + 1, mid, a + n - mid);
}
static void bvh_build(void) {
    tidx = malloc(sizeof(int) * ntri); cen = malloc(12 * (size_t)ntri); tlo = malloc(12 * (size_t)ntri); thi = malloc(12 * (size_t)ntri);
    for (int t = 0; t < ntri; t++) {
        tidx[t] = t;
        for (int c = 0; c < 3; c++) {
            float a = tris[t].p[0][c], b = tris[t].p[1][c], d = tris[t].p[2][c];
            tlo[t * 3 + c] = fminf(a, fminf(b, d)); thi[t * 3 + c] = fmaxf(a, fmaxf(b, d)); cen[t * 3 + c] = (a + b + d) / 3;
        }
    }
    nodes = malloc(sizeof(Node) * (size_t)(2 * ntri + 1)); nnode = 1; build(0, 0, ntri);
    tv0 = malloc(12 * (size_t)ntri); te1 = malloc(12 * (size_t)ntri); te2 = malloc(12 * (size_t)ntri);
    for (int i = 0; i < ntri; i++) {
        Tri *T = &tris[tidx[i]];
        for (int c = 0; c < 3; c++) { tv0[i * 3 + c] = T->p[0][c]; te1[i * 3 + c] = T->p[1][c] - T->p[0][c]; te2[i * 3 + c] = T->p[2][c] - T->p[0][c]; }
    }
    free(cen); free(tlo); free(thi);
    fprintf(stderr, "bvh: %d triangles, %d nodes\n", ntri, nnode);
}

/* closest hit along o + t d for t in (tmin, tmax): returns ordered triangle index or -1, with barycentrics u, v */
static int trace(const float *o, const float *d, float tmax, float *th, float *bu, float *bv) {
    float inv[3] = {1.0f / d[0], 1.0f / d[1], 1.0f / d[2]}; int st[128], sp = 0, hit = -1; float best = tmax;
    st[sp++] = 0;
    while (sp) {
        Node *N = &nodes[st[--sp]];
        float t0 = 1e-4f, t1 = best;                          /* slab test */
        for (int c = 0; c < 3; c++) {
            float ta = (N->lo[c] - o[c]) * inv[c], tb = (N->hi[c] - o[c]) * inv[c];
            if (ta > tb) { float x = ta; ta = tb; tb = x; }
            t0 = ta > t0 ? ta : t0; t1 = tb < t1 ? tb : t1; if (t0 > t1) break;
        }
        if (t0 > t1) continue;
        if (N->n) {
            for (int i = N->a; i < N->a + N->n; i++) {
                const float *e1 = &te1[i * 3], *e2 = &te2[i * 3], *v0 = &tv0[i * 3];
                float p[3] = {d[1] * e2[2] - d[2] * e2[1], d[2] * e2[0] - d[0] * e2[2], d[0] * e2[1] - d[1] * e2[0]};
                float det = e1[0] * p[0] + e1[1] * p[1] + e1[2] * p[2]; if (fabsf(det) < 1e-12f) continue;
                float id = 1.0f / det, s[3] = {o[0] - v0[0], o[1] - v0[1], o[2] - v0[2]};
                float u = (s[0] * p[0] + s[1] * p[1] + s[2] * p[2]) * id; if (u < 0 || u > 1) continue;
                float q[3] = {s[1] * e1[2] - s[2] * e1[1], s[2] * e1[0] - s[0] * e1[2], s[0] * e1[1] - s[1] * e1[0]};
                float v = (d[0] * q[0] + d[1] * q[1] + d[2] * q[2]) * id; if (v < 0 || u + v > 1) continue;
                float t = (e2[0] * q[0] + e2[1] * q[1] + e2[2] * q[2]) * id;
                if (t > 1e-4f && t < best) { best = t; hit = i; *bu = u; *bv = v; }
            }
        } else {
            /* visit the nearer child first: push the farther one first */
            int l = N->a, r = N->a + 1; float cl = 0, cr = 0;
            for (int c = 0; c < 3; c++) { cl += (nodes[l].lo[c] + nodes[l].hi[c]) * d[c]; cr += (nodes[r].lo[c] + nodes[r].hi[c]) * d[c]; }
            if (sp > 126) { fprintf(stderr, "bvh too deep\n"); exit(3); }
            if (cl < cr) { st[sp++] = r; st[sp++] = l; } else { st[sp++] = l; st[sp++] = r; }
        }
    }
    *th = best; return hit;
}

/* ---------------------------------------------------------------- random numbers and sampling */
static inline uint32_t pcg(uint64_t *s) {
    uint64_t o = *s; *s = o * 6364136223846793005ULL + 1442695040888963407ULL;
    uint32_t x = (uint32_t)(((o >> 18u) ^ o) >> 27u), r = (uint32_t)(o >> 59u); return (x >> r) | (x << ((32 - r) & 31));
}
static inline float rnd01(uint64_t *s) { return (pcg(s) >> 8) * (1.0f / 16777216.0f); }
/* cosine-weighted direction around n from (u1, u2) in [0,1)^2: a uniform point on the unit disc lifted to the hemisphere */
static void cosdir(const float *n, const float *t1, const float *t2, float u1, float u2, float *d) {
    float r = sqrtf(u1), ph = 6.28318531f * u2, x = r * cosf(ph), y = r * sinf(ph), z = sqrtf(fmaxf(0.0f, 1.0f - u1));
    for (int c = 0; c < 3; c++) d[c] = x * t1[c] + y * t2[c] + z * n[c];
}
static void frame(const float *n, float *t1, float *t2) {
    float a[3] = {fabsf(n[0]) < 0.9f ? 1.f : 0.f, fabsf(n[0]) < 0.9f ? 0.f : 1.f, 0.f};
    t1[0] = n[1] * a[2] - n[2] * a[1]; t1[1] = n[2] * a[0] - n[0] * a[2]; t1[2] = n[0] * a[1] - n[1] * a[0];
    float l = sqrtf(t1[0] * t1[0] + t1[1] * t1[1] + t1[2] * t1[2]); for (int c = 0; c < 3; c++) t1[c] /= l;
    t2[0] = n[1] * t1[2] - n[2] * t1[1]; t2[1] = n[2] * t1[0] - n[0] * t1[2]; t2[2] = n[0] * t1[1] - n[1] * t1[0];
}

/* ---------------------------------------------------------------- what a ray sees at a hit */
static int P_BOUNCES = 3, P_RRSTART = 2, P_QMC = 1; static float P_EPS = 0.5f;
/* hit point, shading normal and the direct term D of the surface there (nearest lightmap texel, the same lookup vct_bake.c
   uses when it injects light into the voxels). Surfaces with no lightmap page carry no direct light but still block and reflect. */
static void surface(int hi, float bu, float bv, const float *o, const float *d, float th, float *x, float *n, float *Dv) {
    Tri *T = &tris[tidx[hi]]; float b0 = 1 - bu - bv;
    for (int c = 0; c < 3; c++) { x[c] = o[c] + d[c] * th; n[c] = b0 * T->n[0][c] + bu * T->n[1][c] + bv * T->n[2][c]; }
    float nl = sqrtf(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]); if (nl > 1e-6f) for (int c = 0; c < 3; c++) n[c] /= nl;
    Dv[0] = Dv[1] = Dv[2] = 0;
    if (T->page < 0) return;
    Page *P = &pg[T->page];
    float uu = b0 * T->uv[0][0] + bu * T->uv[1][0] + bv * T->uv[2][0], vv = b0 * T->uv[0][1] + bu * T->uv[1][1] + bv * T->uv[2][1];
    int tx = (int)floorf(uu * P->w), ty = (int)floorf(vv * P->h);
    if (tx < 0 || ty < 0 || tx >= P->w || ty >= P->h) return;
    size_t q = (size_t)ty * P->w + tx; for (int c = 0; c < 3; c++) Dv[c] = P->D[q * 3 + c];
}

/* one path from texel point p (normal n) along first direction d. Returns its radiance estimate in rgb; *aohit = 1 if the
   first ray met geometry within aorange. */
static void path(const float *p, const float *n, const float *d0, float albedo, float maxd, float aor, uint64_t *rs, float *rgb, int *aohit) {
    float o[3], d[3], w = albedo;                               /* w: path weight (throughput) carried to the next hit */
    for (int c = 0; c < 3; c++) { o[c] = p[c] + n[c] * P_EPS; d[c] = d0[c]; }
    rgb[0] = rgb[1] = rgb[2] = 0; *aohit = 0;
    for (int b = 1; b <= P_BOUNCES; b++) {
        float th, bu, bv; int h = trace(o, d, maxd, &th, &bu, &bv);
        if (b == 1 && h >= 0 && th <= aor) *aohit = 1;
        if (h < 0) break;                                       /* escaped the scene: no light (as VCT outside its volume) */
        float x[3], hn[3], Dv[3]; surface(h, bu, bv, o, d, th, x, hn, Dv);
        if (hn[0] * d[0] + hn[1] * d[1] + hn[2] * d[2] > 0) break;   /* back of a surface: one-sided, sends no light */
        for (int c = 0; c < 3; c++) rgb[c] += w * Dv[c];        /* the hit surface reflects albedo * D toward us */
        if (b == P_BOUNCES) break;
        if (b >= P_RRSTART) {                                    /* Russian roulette: survive with q, weight / q, unbiased */
            float q = albedo < 0.95f ? albedo : 0.95f; if (rnd01(rs) >= q) break; w /= q;
        }
        w *= albedo;                                            /* next hit's light reaches us after one more reflection */
        float t1[3], t2[3]; frame(hn, t1, t2); cosdir(hn, t1, t2, rnd01(rs), rnd01(rs), d);
        for (int c = 0; c < 3; c++) o[c] = x[c] + hn[c] * P_EPS;
    }
}

static void pt_gather(float albedo, float maxd, float aor, int spp, int minspp, float tol, uint32_t seed, float **errmap) {
    const double g = 1.32471795724474602596;                     /* R2 low-discrepancy sequence (plastic constant) */
    const float a1 = (float)(1.0 / g), a2 = (float)(1.0 / (g * g));
    long totS = 0, totT = 0; double errSum = 0;
    for (int k = 0; k < npg; k++) {
        Page *P = &pg[k]; size_t n = (size_t)P->w * P->h;
        errmap[k] = calloc(n, 4);
#pragma omp parallel for schedule(dynamic, 64) reduction(+:totS, totT, errSum)
        for (long o = 0; o < (long)n; o++) {
            if (!P->cov[o]) continue;
            uint64_t rs = ((uint64_t)seed << 40) ^ ((uint64_t)k << 32) ^ (uint64_t)o; pcg(&rs); pcg(&rs);
            float *p = &P->pos[o * 3], *nn = &P->nrm[o * 3], t1[3], t2[3]; frame(nn, t1, t2);
            float rot1 = rnd01(&rs), rot2 = rnd01(&rs);           /* Cranley-Patterson rotation: each texel its own shifted R2 */
            double sum[3] = {0, 0, 0}, mean = 0, m2 = 0; int hits = 0, s = 0;
            while (s < spp) {
                float u1, u2;
                if (P_QMC) { u1 = rot1 + a1 * (s + 1); u2 = rot2 + a2 * (s + 1); u1 -= floorf(u1); u2 -= floorf(u2); }
                else { u1 = rnd01(&rs); u2 = rnd01(&rs); }
                float d[3], rgb[3]; int ah; cosdir(nn, t1, t2, u1, u2, d);
                path(p, nn, d, albedo, maxd, aor, &rs, rgb, &ah);
                for (int c = 0; c < 3; c++) sum[c] += rgb[c]; hits += ah; s++;
                double lum = (rgb[0] + rgb[1] + rgb[2]) / 3.0, dl = lum - mean; mean += dl / s; m2 += dl * (lum - mean);   /* Welford */
                if (s >= minspp && s < spp && (s & 7) == 0) {     /* adaptive: stop when the relative standard error is small */
                    double se = sqrt(m2 / (s - 1) / s);
                    if (se <= tol * fmax(mean, 1e-3)) break;
                }
            }
            for (int c = 0; c < 3; c++) P->B[o * 3 + c] = (float)(sum[c] / s);
            P->AO[o] = 1.0f - (float)hits / s;
            float se = s > 1 ? (float)sqrt(m2 / (s - 1) / s) : 0; errmap[k][o] = se;
            totS += s; totT++; errSum += se;
        }
    }
    fprintf(stderr, "gather: %ld texels, %.1f samples per texel on average, mean standard error of B %.4f\n", totT, totT ? (double)totS / totT : 0.0, totT ? errSum / totT : 0.0);
}

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: pt_bake scene.bin out.bin [albedo=0.4] [maxdist=1500] [aorange=160]\n"); return 1; }
    if (getenv("VCT_SPOT")) F_SPOT = atoi(getenv("VCT_SPOT"));
    if (getenv("VCT_SPOTCUT")) F_SPOTCUT = atoi(getenv("VCT_SPOTCUT"));
    if (getenv("VCT_TYPE_SCALE")) sscanf(getenv("VCT_TYPE_SCALE"), "%f,%f,%f", &K_TSCALE[1], &K_TSCALE[2], &K_TSCALE[3]);
    int spp = getenv("PT_SPP") ? atoi(getenv("PT_SPP")) : 64; if (spp < 1) spp = 1;
    int minspp = getenv("PT_MINSPP") ? atoi(getenv("PT_MINSPP")) : spp; if (minspp < 2) minspp = 2; if (minspp > spp) minspp = spp;
    float tol = getenv("PT_TOL") ? atof(getenv("PT_TOL")) : 0.05f;
    if (getenv("PT_BOUNCES")) P_BOUNCES = atoi(getenv("PT_BOUNCES")); if (P_BOUNCES < 1) P_BOUNCES = 1;
    if (getenv("PT_RRSTART")) P_RRSTART = atoi(getenv("PT_RRSTART")); if (P_RRSTART < 1) P_RRSTART = 1;
    if (getenv("PT_QMC")) P_QMC = atoi(getenv("PT_QMC"));
    if (getenv("PT_EPS")) P_EPS = atof(getenv("PT_EPS"));
    uint32_t seed = getenv("PT_SEED") ? (uint32_t)atoi(getenv("PT_SEED")) : 1u;
    float albedo = argc > 3 ? atof(argv[3]) : 0.4f, maxd = argc > 4 ? atof(argv[4]) : 1500.f, aor = argc > 5 ? atof(argv[5]) : 160.f;

    FILE *f = fopen(argv[1], "rb"); char mg[4]; if (!f || fread(mg, 1, 4, f) != 4 || memcmp(mg, "VCT1", 4)) { fprintf(stderr, "not a scene.bin\n"); return 2; }
#define RD(p, sz, n) do { if (fread((p), (sz), (n), f) != (size_t)(n)) { fprintf(stderr, "scene.bin is cut short or damaged\n"); return 2; } } while (0)
    int32_t hd[3]; RD(bb, 4, 6); RD(hd, 4, 3); ntri = hd[0]; nlight = hd[1]; npg = hd[2];
    if (ntri < 1 || nlight < 0 || npg < 1 || npg > MAXPG) { fprintf(stderr, "scene.bin header is not valid (%d triangles, %d lights, %d pages)\n", ntri, nlight, npg); return 2; }
    for (int k = 0; k < npg; k++) { int32_t d[2]; RD(d, 4, 2); if (d[0] < 1 || d[1] < 1 || d[0] > 16384 || d[1] > 16384) { fprintf(stderr, "bad lightmap page size\n"); return 2; } pg[k].w = d[0]; pg[k].h = d[1]; }
    for (int k = 0; k < npg; k++) { int32_t d[2]; RD(d, 4, 2); if (d[0] < 0 || d[1] < 0 || d[0] > 16384 || d[1] > 16384) { fprintf(stderr, "bad mask page size\n"); return 2; } pg[k].mw = d[0]; pg[k].mh = d[1]; pg[k].mask = d[0] && d[1] ? malloc((size_t)d[0] * d[1]) : NULL; if (pg[k].mask) RD(pg[k].mask, 1, (size_t)d[0] * d[1]); }
    lights = malloc(sizeof(Light) * (nlight ? nlight : 1)); if (nlight) RD(lights, sizeof(Light), nlight);
    tris = malloc(sizeof(Tri) * ntri); RD(tris, sizeof(Tri), ntri); fclose(f);
    fprintf(stderr, "tris %d lights %d albedo %.2f maxdist %.0f aorange %.0f | spp %d (min %d, tol %.3f) bounces %d rr from %d eps %.2f seed %u\n",
            ntri, nlight, albedo, maxd, aor, spp, minspp, tol, P_BOUNCES, P_RRSTART, P_EPS, seed);
#ifdef _OPENMP
    double t0 = omp_get_wtime();
#endif
    raster(); direct(); bvh_build();
    float *errmap[MAXPG]; pt_gather(albedo, maxd, aor, spp, minspp, tol, seed, errmap);
#ifdef _OPENMP
    fprintf(stderr, "bake time %.2f s on %d threads\n", omp_get_wtime() - t0, omp_get_max_threads());
#endif
    f = fopen(argv[2], "wb"); if (!f) { fprintf(stderr, "cannot write %s\n", argv[2]); return 3; }
    for (int k = 0; k < npg; k++) {
        size_t n = (size_t)pg[k].w * pg[k].h; int32_t d[2] = {pg[k].w, pg[k].h}; fwrite(d, 4, 2, f);
        fwrite(pg[k].D, 4, n * 3, f); fwrite(pg[k].B, 4, n * 3, f); fwrite(pg[k].cov, 1, n, f); fwrite(pg[k].AO, 4, n, f);
    }
    fclose(f);
    if (getenv("PT_ERRMAP")) { f = fopen(getenv("PT_ERRMAP"), "wb"); for (int k = 0; k < npg; k++) fwrite(errmap[k], 4, (size_t)pg[k].w * pg[k].h, f); fclose(f); }
    for (int k = 0; k < npg; k++) free(errmap[k]);
    return 0;
}

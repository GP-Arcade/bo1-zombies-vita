/* vct_bake.c - offline voxel cone tracing bake of a map's static light into lightmap-texel light (research tool, 2026-12-10).
 * Follows the LUMEN CYCLE write-up (Crassin et al. 2011 + "VCT+" corrections), run on the PC instead of a Vita core:
 *   1. rasterise every lightmap texel's world position and normal from the zone's triangles,
 *   2. direct light per texel  D = 2 * primaryMask * lightColour * spotCone   (the HD MODE world shader's own term),
 *   3. voxelise the world (coverage-weighted opacity) and inject the texels' reflected light, albedo * D, into six
 *      anisotropic radiance faces per voxel; build mips (plain 2x2x2 average, premultiplied),
 *   4. per texel, 6 cones over the cosine hemisphere (1 + 5 at 60 degrees, aperture 60) march the mips front to back with
 *      the VCT+ per-step opacity correction  a' = 1 - (1-a)^(step/voxel)  -> bounce light B.
 * Output (vct_out.bin): per page  w h  float D[w*h*3]  float B[w*h*3]  u8 covered[w*h].
 * Usage: vct_bake scene.bin out.bin [voxel=20] [albedo=0.4] [maxdist=1500] */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#ifdef _OPENMP
#include <omp.h>
#endif

typedef struct { float p[3][3], uv[3][2], n[3][3]; int16_t page, light; } Tri;
typedef struct { int32_t type; float col[3], dir[3], org[3], radius, cosout, cosin; } Light;
typedef struct { int w, h; float *D, *B, *AO; uint8_t *cov; float *pos, *nrm, *area, *score; int16_t *light; uint8_t *mask; int mw, mh; } Page;

#define MAXPG 8
static Page pg[MAXPG]; static int npg = 2;
/* Revision switches (audit follow-up, 2026-12-11). All default 0 = the original behaviour, so every earlier output can be reproduced. */
static int F_SINGLE = 0; /* VCT_SINGLE=1: AO alpha is accumulated inside the bounce march (t <= AO range) instead of a second march */
static int F_DIR = 0;    /* VCT_DIROPAC=1: six directional opacities + directional front-to-back mip pre-integration (replaces scalar opacity / plain 2x2x2 average) */
static int F_INJ = 0;    /* VCT_INJFRONT=1: a surface injects its full reflected radiance into every front-facing face (weight 1) instead of splitting it n^2 across faces; with directional opacity the projected area is carried by the opacity */
static int F_SPLAT = 0;  /* VCT_SPLAT=1: each surface sample is distributed over the 8 voxels around it (trilinear, cell-centred) instead of one voxel; removes the voxel-boundary phase dependence */
static int F_AOSELF = 0; /* VCT_AOSELF=1: AO ignores the originating surface's own axis opacity while the sample is within its own footprint of the surface plane (needs VCT_DIROPAC=1, VCT_SINGLE=1) */
static float K_AOLAMBDA = 0.0f; /* VCT_AOLAMBDA=l: AO distance weight 1/(1+l*t/100) (single pass only) */
static float K_NOFF = 0.9f, K_T0 = 1.0f; /* VCT_NOFF / VCT_T0: probe offset along the normal and first cone step, in voxels (defaults = original) */
static __thread int K_SKIP = -1;         /* axis whose directional opacity is ignored by the current AO sample (-1 none) */
static float K_AONOFF = -1.0f, K_AOT0 = -1.0f; /* VCT_AONOFF / VCT_AOT0: AO probe offset / first step in voxels; unset (-1) = AO shares the bounce values (earlier behaviour); set = AO gets its own march (needs VCT_SINGLE=1) */
static __thread int K_WANTAL = 0;
static float K_TSCALE[4] = {1, 1, 1, 1}; /* VCT_TYPE_SCALE=sun,spot,omni: per-type multiplier on the direct term D (default 1,1,1). The HD-vs-D regression of PR #11 found about 0.078, 0.25, 0.15 */
static int F_SPOTCUT = 0; /* VCT_SPOTCUT=1 (with VCT_SPOT=1): zero spot light outside the geometric cone (cos < cosout, axis -dir) */
/* diagnostic knobs for the mip/leak investigation; defaults reproduce the production march exactly */
static int K_DFORCE = -1;      /* VCT_DBG_LEVEL=L: sample only mip level L */
static int K_DNOLERP = 0;      /* VCT_DBG_NOLERP=1: nearest mip level instead of lerp between two */
static float K_DLODBIAS = 0;   /* VCT_DBG_LODBIAS=b: added to the mip level choice */
static float K_DSTEPF = 0.55f; /* VCT_DBG_STEPF=f: step = f * footprint diameter */
static float K_DFWD = 0;       /* VCT_DBG_FWD=f: shift the sample position along the cone by f * (cell size of the sampled level) */
static int K_DPERP = 0;        /* VCT_DBG_PERP=1: mips take the max over the four perpendicular columns instead of the mean (diagnostic only; thickens walls) */
static int F_AOQ = 0; static int AOQ_M = 5; static float AOQ_TILT = 60, AOQ_TANR = 0.577f, AOQ_TANC = 0.577f, AOQ_WC = 0.25f, AOQ_AZ = 0;
 /* VCT_AOQ=m,tiltDeg,tanRing,tanCenter,centreWeight[,azimuthOffsetDeg]: AO uses its own cone set (1 centre cone + m ring cones) instead of the bounce cones; needs VCT_SINGLE=1. Original set = 5,60,0.577,0.577,0.25 */
static float K_AOGAMMA = 1.0f; /* VCT_AOGAMMA=g: occlusion' = 1 - (1-occlusion)^g (g>1 strengthens partial occlusion); 1 = off */
static int F_SPOT = 0;   /* VCT_SPOT=1: spot lights take no cone term (the primary mask already holds cone and falloff) */
static float bb[6];
static int ntri, nlight;
static Tri *tris; static Light *lights;

typedef struct { int nx, ny, nz; float *a; float *ad; float *r; } Level;   /* a: opacity, r: 18 premultiplied radiance floats */
static Level lv[12]; static int nlv; static float vox = 20.0f;

static inline float sat(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }

static void raster(void) {
    for (int k = 0; k < npg; k++) {
        size_t n = (size_t)pg[k].w * pg[k].h;
        pg[k].pos = calloc(n * 3, 4); pg[k].nrm = calloc(n * 3, 4); pg[k].area = calloc(n, 4);
        pg[k].light = calloc(n, 2); pg[k].score = calloc(n, 4); pg[k].cov = calloc(n, 1);
        pg[k].AO = malloc(n * 4); for (size_t q = 0; q < n; q++) pg[k].AO[q] = 1.0f; pg[k].D = calloc(n * 3, 4); pg[k].B = calloc(n * 3, 4);
    }
    long tot = 0;
    for (int t = 0; t < ntri; t++) {
        Tri *T = &tris[t]; if (T->page < 0) continue; Page *P = &pg[T->page];
        float x[3], y[3];
        for (int i = 0; i < 3; i++) { x[i] = T->uv[i][0] * P->w; y[i] = T->uv[i][1] * P->h; }
        float det = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2]);
        if (fabsf(det) < 1e-6f) continue;
        float ew[3] = {T->p[1][0] - T->p[0][0], T->p[1][1] - T->p[0][1], T->p[1][2] - T->p[0][2]};
        float fw[3] = {T->p[2][0] - T->p[0][0], T->p[2][1] - T->p[0][1], T->p[2][2] - T->p[0][2]};
        float cx = ew[1] * fw[2] - ew[2] * fw[1], cy = ew[2] * fw[0] - ew[0] * fw[2], cz = ew[0] * fw[1] - ew[1] * fw[0];
        float worldA = 0.5f * sqrtf(cx * cx + cy * cy + cz * cz), uvA = 0.5f * fabsf(det);
        float texA = worldA / uvA;                       /* world area per texel */
        int x0 = (int)floorf(fminf(x[0], fminf(x[1], x[2])) - 0.5f), x1 = (int)ceilf(fmaxf(x[0], fmaxf(x[1], x[2])) + 0.5f);
        int y0 = (int)floorf(fminf(y[0], fminf(y[1], y[2])) - 0.5f), y1 = (int)ceilf(fmaxf(y[0], fmaxf(y[1], y[2])) + 0.5f);
        if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > P->w) x1 = P->w; if (y1 > P->h) y1 = P->h;
        for (int yy = y0; yy < y1; yy++) for (int xx = x0; xx < x1; xx++) {
            float px = xx + 0.5f, py = yy + 0.5f;
            float l0 = ((y[1] - y[2]) * (px - x[2]) + (x[2] - x[1]) * (py - y[2])) / det;
            float l1 = ((y[2] - y[0]) * (px - x[2]) + (x[0] - x[2]) * (py - y[2])) / det;
            float l2 = 1 - l0 - l1;
            /* nearest point of the triangle to the texel centre (clamp the barycentrics): triangles are often smaller than a texel */
            if (l0 < 0 || l1 < 0 || l2 < 0) {
                l0 = l0 < 0 ? 0 : l0; l1 = l1 < 0 ? 0 : l1; l2 = l2 < 0 ? 0 : l2; float sm = l0 + l1 + l2; if (sm < 1e-6f) continue; l0 /= sm; l1 /= sm; l2 /= sm;
            }
            float qx = l0 * x[0] + l1 * x[1] + l2 * x[2], qy = l0 * y[0] + l1 * y[1] + l2 * y[2];
            float dist = sqrtf((qx - px) * (qx - px) + (qy - py) * (qy - py));
            if (dist > 0.8f) continue;
            size_t o = (size_t)yy * P->w + xx;
            float score = dist * 1000.0f - fminf(worldA, 500.0f) * 0.001f;          /* nearest first, then the larger triangle */
            if (P->cov[o] && P->score[o] <= score) continue;
            float n[3], q[3];
            for (int c = 0; c < 3; c++) { q[c] = l0 * T->p[0][c] + l1 * T->p[1][c] + l2 * T->p[2][c]; n[c] = l0 * T->n[0][c] + l1 * T->n[1][c] + l2 * T->n[2][c]; }
            float nl = sqrtf(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]); if (nl < 1e-4f) continue;
            for (int c = 0; c < 3; c++) { P->pos[o * 3 + c] = q[c]; P->nrm[o * 3 + c] = n[c] / nl; }
            P->area[o] = texA; P->light[o] = T->light; P->cov[o] = 1; P->score[o] = score; tot++;
        }
    }
    for (int k = 0; k < npg; k++) { long c = 0; for (size_t i = 0; i < (size_t)pg[k].w * pg[k].h; i++) c += pg[k].cov[i] != 0; fprintf(stderr, "page %d: %dx%d texels, %ld covered\n", k, pg[k].w, pg[k].h, c); }
}

static void direct(void) {
    long lit = 0, litt[4] = {0, 0, 0, 0};
    for (int k = 0; k < npg; k++) {
        Page *P = &pg[k];
        for (int yy = 0; yy < P->h; yy++) for (int xx = 0; xx < P->w; xx++) {
            size_t o = (size_t)yy * P->w + xx; if (!P->cov[o]) continue;
            int li = P->light[o]; if (li <= 0 || li >= nlight || !P->mask) continue;
            Light *L = &lights[li]; if (L->type < 1) continue;
            /* mask sample at the texel centre (bilinear) */
            float u = (xx + 0.5f) / P->w * P->mw - 0.5f, v = (yy + 0.5f) / P->h * P->mh - 0.5f;
            int u0 = (int)floorf(u), v0 = (int)floorf(v); float fu = u - u0, fv = v - v0; float g = 0;
            for (int j = 0; j < 4; j++) {
                int ux = u0 + (j & 1), vy = v0 + (j >> 1); if (ux < 0) ux = 0; if (vy < 0) vy = 0; if (ux >= P->mw) ux = P->mw - 1; if (vy >= P->mh) vy = P->mh - 1;
                float w = ((j & 1) ? fu : 1 - fu) * ((j >> 1) ? fv : 1 - fv); g += w * P->mask[(size_t)vy * P->mw + ux];
            }
            g = g / 255.0f * 2.0f;
            float cone = 1.0f;
            if (L->type == 2 && !F_SPOT) {
                float d[3] = {P->pos[o * 3] - L->org[0], P->pos[o * 3 + 1] - L->org[1], P->pos[o * 3 + 2] - L->org[2]};
                float dl = sqrtf(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]); if (dl < 1e-3f) dl = 1;
                float cs = (d[0] * L->dir[0] + d[1] * L->dir[1] + d[2] * L->dir[2]) / dl;
                float lo = L->cosout < L->cosin ? L->cosout : L->cosin, hi = L->cosout < L->cosin ? L->cosin : L->cosout;
                cone = hi > lo ? sat((cs - lo) / (hi - lo)) : (cs >= lo);
            }
            if (L->type == 2 && F_SPOT && F_SPOTCUT) {
                float d[3] = {P->pos[o * 3] - L->org[0], P->pos[o * 3 + 1] - L->org[1], P->pos[o * 3 + 2] - L->org[2]};
                float dl = sqrtf(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]); if (dl < 1e-3f) dl = 1;
                float cs = -(d[0] * L->dir[0] + d[1] * L->dir[1] + d[2] * L->dir[2]) / dl;
                if (cs < fminf(L->cosout, L->cosin)) cone = 0;
            }
            if (L->type >= 1 && L->type <= 3) cone *= K_TSCALE[L->type];
            for (int c = 0; c < 3; c++) P->D[o * 3 + c] = g * cone * L->col[c];
            if (g * cone > 0) { lit++; if (L->type >= 1 && L->type <= 3) litt[L->type]++; }
        }
    }
    fprintf(stderr, "direct: %ld texels lit (sun %ld, spot %ld, omni %ld)\n", lit, litt[1], litt[2], litt[3]);
}

/* VCT_DSTATS=1: per light type coverage and intensity distribution of the direct term, plus where the energy sits relative to the light's geometry */
static int cmpf(const void *a, const void *b) { float x = *(const float *)a, y = *(const float *)b; return x < y ? -1 : x > y; }
static void direct_stats(void) {
    const char *nm[4] = {"?", "sun", "spot", "omni"};
    for (int ty = 1; ty <= 3; ty++) {
        long cov = 0, withLight = 0, lit = 0, maskNoLight = 0, dPosMaskZero = 0; double en = 0, enBin[3] = {0, 0, 0}; long nBin[3] = {0, 0, 0};
        size_t cap = 1 << 20, nv = 0; float *v = malloc(cap * 4);
        for (int k = 0; k < npg; k++) {
            Page *P = &pg[k];
            for (int yy = 0; yy < P->h; yy++) for (int xx = 0; xx < P->w; xx++) {
                size_t o = (size_t)yy * P->w + xx; if (!P->cov[o]) continue;
                int li = P->light[o]; float u = (xx + 0.5f) / P->w * P->mw - 0.5f, vv = (yy + 0.5f) / P->h * P->mh - 0.5f;
                int ux = (int)floorf(u + 0.5f), vy = (int)floorf(vv + 0.5f); if (ux < 0) ux = 0; if (vy < 0) vy = 0; if (ux >= P->mw) ux = P->mw - 1; if (vy >= P->mh) vy = P->mh - 1;
                int mv = P->mask ? P->mask[(size_t)vy * P->mw + ux] : 0;
                if (li <= 0 || li >= nlight) { if (ty == 1 && mv > 0) maskNoLight++; continue; }
                Light *L = &lights[li]; if (L->type != ty) continue;
                cov++; float lum = (P->D[o * 3] + P->D[o * 3 + 1] + P->D[o * 3 + 2]) / 3.0f;
                if (mv == 0 && lum > 0) dPosMaskZero++;
                if (lum <= 0) continue; lit++; en += lum; if (nv == cap) { cap *= 2; v = realloc(v, cap * 4); } v[nv++] = lum;
                int bin = 0; float d[3] = {P->pos[o * 3] - L->org[0], P->pos[o * 3 + 1] - L->org[1], P->pos[o * 3 + 2] - L->org[2]};
                float dl = sqrtf(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]); if (dl < 1e-3f) dl = 1;
                if (ty == 2) { float cs = -(d[0] * L->dir[0] + d[1] * L->dir[1] + d[2] * L->dir[2]) / dl; float lo = fminf(L->cosout, L->cosin), hi = fmaxf(L->cosout, L->cosin); bin = cs >= hi ? 0 : cs >= lo ? 1 : 2; }
                else if (ty == 3) { float r = dl / (L->radius > 1 ? L->radius : 1); bin = r < 0.5f ? 0 : r < 1.0f ? 1 : 2; }
                enBin[bin] += lum; nBin[bin]++;
            }
        }
        qsort(v, nv, 4, cmpf);
        printf("type %-4s: assigned texels %ld, lit %ld (%.1f%%), lit with mask 0: %ld | D luminance p10 %.3f p50 %.3f p90 %.3f max %.3f mean %.3f\n", nm[ty], cov, lit, cov ? 100.0 * lit / cov : 0.0, dPosMaskZero,
               nv ? v[nv / 10] : 0, nv ? v[nv / 2] : 0, nv ? v[nv * 9 / 10] : 0, nv ? v[nv - 1] : 0, lit ? en / lit : 0);
        if (ty == 2) printf("   spot geometry (-dir axis): core(cos>=cosin) %ld texels %.1f%% energy | edge %ld %.1f%% | outside cosout %ld %.1f%%\n", nBin[0], 100 * enBin[0] / (en + 1e-9), nBin[1], 100 * enBin[1] / (en + 1e-9), nBin[2], 100 * enBin[2] / (en + 1e-9));
        if (ty == 3) printf("   omni distance/radius: <0.5 %ld texels %.1f%% energy | <1 %ld %.1f%% | >=1 %ld %.1f%%\n", nBin[0], 100 * enBin[0] / (en + 1e-9), nBin[1], 100 * enBin[1] / (en + 1e-9), nBin[2], 100 * enBin[2] / (en + 1e-9));
        if (ty == 1) printf("   texels with mask>0 but no light assigned: %ld\n", maskNoLight);
        free(v);
    }
}

static inline size_t vidx(const Level *l, int x, int y, int z) { return ((size_t)z * l->ny + y) * l->nx + x; }

static void voxelise(float albedo) {
    int nx = (int)ceilf((bb[3] - bb[0]) / vox), ny = (int)ceilf((bb[4] - bb[1]) / vox), nz = (int)ceilf((bb[5] - bb[2]) / vox);
    fprintf(stderr, "voxel grid %d x %d x %d at %.0f = %.1f M voxels\n", nx, ny, nz, vox, (double)nx * ny * nz / 1e6);
    lv[0].nx = nx; lv[0].ny = ny; lv[0].nz = nz;
    size_t n = (size_t)nx * ny * nz;
    lv[0].a = calloc(n, 4); lv[0].r = calloc(n * 18, 4);
    if (F_DIR) lv[0].ad = calloc(n * 6, 4);
    float *areaT = calloc(n, 4);
    /* occupancy: area-sampled triangles */
    for (int t = 0; t < ntri; t++) {
        Tri *T = &tris[t];
        float ew[3], fw[3]; for (int c = 0; c < 3; c++) { ew[c] = T->p[1][c] - T->p[0][c]; fw[c] = T->p[2][c] - T->p[0][c]; }
        float cx = ew[1] * fw[2] - ew[2] * fw[1], cy = ew[2] * fw[0] - ew[0] * fw[2], cz = ew[0] * fw[1] - ew[1] * fw[0];
        float A = 0.5f * sqrtf(cx * cx + cy * cy + cz * cz); if (A < 1e-3f) continue;
        float le = fmaxf(sqrtf(ew[0] * ew[0] + ew[1] * ew[1] + ew[2] * ew[2]), sqrtf(fw[0] * fw[0] + fw[1] * fw[1] + fw[2] * fw[2]));
        int m = (int)ceilf(le / (vox * 0.5f)); if (m < 1) m = 1; if (m > 400) m = 400;
        float wA = A / ((float)m * m);
        for (int i = 0; i < m; i++) for (int j = 0; j < m - i; j++) {
            for (int up = 0; up < (j < m - i - 1 ? 2 : 1); up++) {
                float s = (i + (up ? 2.0f / 3 : 1.0f / 3)) / m, u = (j + (up ? 2.0f / 3 : 1.0f / 3)) / m;
                float w = up ? 1 : 1; (void)w;
                float q[3]; for (int c = 0; c < 3; c++) q[c] = T->p[0][c] + s * ew[c] + u * fw[c];
                int ncorner = F_SPLAT ? 8 : 1; float fq[3] = {(q[0] - bb[0]) / vox, (q[1] - bb[1]) / vox, (q[2] - bb[2]) / vox};
                int bx = F_SPLAT ? (int)floorf(fq[0] - 0.5f) : (int)floorf(fq[0]), by = F_SPLAT ? (int)floorf(fq[1] - 0.5f) : (int)floorf(fq[1]), bz = F_SPLAT ? (int)floorf(fq[2] - 0.5f) : (int)floorf(fq[2]);
                float tx = F_SPLAT ? fq[0] - 0.5f - bx : 0, ty = F_SPLAT ? fq[1] - 0.5f - by : 0, tz = F_SPLAT ? fq[2] - 0.5f - bz : 0;
                for (int cn = 0; cn < ncorner; cn++) {
                    int ix = bx + (cn & 1), iy = by + ((cn >> 1) & 1), iz = bz + (cn >> 2);
                    float ww = F_SPLAT ? ((cn & 1) ? tx : 1 - tx) * (((cn >> 1) & 1) ? ty : 1 - ty) * ((cn >> 2) ? tz : 1 - tz) : 1.0f;
                    if (ww <= 0 || ix < 0 || iy < 0 || iz < 0 || ix >= nx || iy >= ny || iz >= nz) continue;
                    float wAs = wA * ww;
                    size_t vi = vidx(&lv[0], ix, iy, iz);
                    lv[0].a[vi] += wAs;
                    if (F_DIR) {             /* projected area along each axis: wAs*|n_axis| (same for +/- travel direction at level 0) */
                        float b0 = 1 - s - u, gn[3];
                        for (int c = 0; c < 3; c++) gn[c] = b0 * T->n[0][c] + s * T->n[1][c] + u * T->n[2][c];
                        float gl = sqrtf(gn[0] * gn[0] + gn[1] * gn[1] + gn[2] * gn[2]);
                        if (gl < 1e-4f) { gn[0] = cx; gn[1] = cy; gn[2] = cz; gl = sqrtf(cx * cx + cy * cy + cz * cz); }
                        for (int ax = 0; ax < 3; ax++) { float pa = wAs * fabsf(gn[ax]) / gl; lv[0].ad[vi * 6 + ax * 2] += pa; lv[0].ad[vi * 6 + ax * 2 + 1] += pa; }
                    }
                    if (T->page >= 0) {            /* inject: the surface point's reflected light (nearest texel's direct term) */
                        Page *P = &pg[T->page]; float b0 = 1 - s - u;
                        float uu = b0 * T->uv[0][0] + s * T->uv[1][0] + u * T->uv[2][0], vv = b0 * T->uv[0][1] + s * T->uv[1][1] + u * T->uv[2][1];
                        int tx = (int)floorf(uu * P->w), ty = (int)floorf(vv * P->h);
                        if (tx >= 0 && ty >= 0 && tx < P->w && ty < P->h) {
                            size_t o = (size_t)ty * P->w + tx;
                            float nn[3]; for (int c = 0; c < 3; c++) nn[c] = b0 * T->n[0][c] + s * T->n[1][c] + u * T->n[2][c];
                            float nl = sqrtf(nn[0] * nn[0] + nn[1] * nn[1] + nn[2] * nn[2]); if (nl > 1e-4f) for (int c = 0; c < 3; c++) nn[c] /= nl;
                            areaT[vi] += wAs;
                            for (int ax = 0; ax < 3; ax++) {
                                float w = F_INJ ? 1.0f : nn[ax] * nn[ax]; int face = ax * 2 + (nn[ax] < 0 ? 1 : 0);
                                for (int c = 0; c < 3; c++) lv[0].r[vi * 18 + face * 3 + c] += w * albedo * P->D[o * 3 + c] * wAs;
                            }
                        }
                    }
                }
            }
        }
    }
    for (size_t i = 0; i < n; i++) { float a = lv[0].a[i] / (vox * vox); lv[0].a[i] = a > 1 ? 1 : a; }
    for (size_t i = 0; i < n; i++) if (areaT[i] > 0) { float s = lv[0].a[i] / areaT[i]; for (int j = 0; j < 18; j++) lv[0].r[i * 18 + j] *= s; }
    if (F_DIR) {   /* directional opacity; face radiance is re-premultiplied by its own directional opacity (r_f * ad_f / a) */
        for (size_t i = 0; i < n; i++) {
            float araw = 0; /* raw (unclamped) scalar area fraction was clamped above; recover ratio from clamped a, which only differs when a>1 */
            araw = lv[0].a[i];
            for (int f = 0; f < 6; f++) {
                float adv = lv[0].ad[i * 6 + f] / (vox * vox);
                if (F_SPLAT == 2) adv = 1.0f - expf(-3.0f * adv);   /* optical-depth domain: a surface split over two voxels along a ray keeps the same total opacity */
                if (adv > 1) adv = 1; lv[0].ad[i * 6 + f] = adv;
                float ratio = araw > 1e-6f ? adv / araw : 0; if (ratio > 1) ratio = 1;
                for (int c = 0; c < 3; c++) lv[0].r[i * 18 + f * 3 + c] *= ratio;
            }
        }
    }
    free(areaT);
    /* mips */
    nlv = 1;
    while (nlv < 10 && (lv[nlv - 1].nx > 2 || lv[nlv - 1].ny > 2 || lv[nlv - 1].nz > 2)) {
        Level *s = &lv[nlv - 1], *d = &lv[nlv];
        d->nx = (s->nx + 1) / 2; d->ny = (s->ny + 1) / 2; d->nz = (s->nz + 1) / 2;
        size_t dn = (size_t)d->nx * d->ny * d->nz; d->a = calloc(dn, 4); d->r = calloc(dn * 18, 4);
        if (F_DIR) {
            d->ad = calloc(dn * 6, 4);
            for (int z = 0; z < d->nz; z++) for (int y = 0; y < d->ny; y++) for (int x = 0; x < d->nx; x++) {
                size_t di = vidx(d, x, y, z);
                for (int f = 0; f < 6; f++) {
                    int ax = f >> 1, plus = f & 1;   /* face f = travel direction +axis if plus (face emits toward -axis side... see sample_level) */
                    float aSum = 0, rSum[3] = {0, 0, 0};
                    for (int col = 0; col < 4; col++) {
                        /* perpendicular coordinates of the column */
                        int u0 = col & 1, v0 = col >> 1; int off[2][3] = {{0}};
                        int p1 = (ax + 1) % 3, p2 = (ax + 2) % 3;
                        float af = 0, rf[3] = {0, 0, 0}; float T = 1;  /* front-to-back compose the two cells along travel */
                        for (int k = 0; k < 2; k++) {
                            int kk = plus ? k : 1 - k;       /* travel +: low cell first; travel -: high cell first */
                            int cc[3]; cc[ax] = 2 * ((ax == 0) ? x : (ax == 1) ? y : z) + kk;
                            int base[3] = {x, y, z}; cc[p1] = 2 * base[p1] + u0; cc[p2] = 2 * base[p2] + v0; (void)off;
                            if (cc[0] >= s->nx || cc[1] >= s->ny || cc[2] >= s->nz) continue;
                            size_t si = vidx(s, cc[0], cc[1], cc[2]);
                            float as = s->ad[si * 6 + f];
                            for (int c = 0; c < 3; c++) rf[c] += T * s->r[si * 18 + f * 3 + c];
                            af += T * as; T *= (1 - as);
                        }
                        if (K_DPERP) { if (af > aSum) { aSum = af; for (int c = 0; c < 3; c++) rSum[c] = rf[c]; } }
                        else { aSum += af; for (int c = 0; c < 3; c++) rSum[c] += rf[c]; }
                    }
                    float dv = K_DPERP ? 1.0f : 4.0f;
                    d->ad[di * 6 + f] = aSum / dv;
                    for (int c = 0; c < 3; c++) d->r[di * 18 + f * 3 + c] = rSum[c] / dv;
                }
            }
            nlv++; continue;
        }
        for (int z = 0; z < d->nz; z++) for (int y = 0; y < d->ny; y++) for (int x = 0; x < d->nx; x++) {
            size_t di = vidx(d, x, y, z); float acc[19] = {0};
            for (int c = 0; c < 8; c++) {
                int sx = 2 * x + (c & 1), sy = 2 * y + ((c >> 1) & 1), sz = 2 * z + (c >> 2);
                if (sx >= s->nx || sy >= s->ny || sz >= s->nz) continue;
                size_t si = vidx(s, sx, sy, sz); acc[18] += s->a[si]; for (int j = 0; j < 18; j++) acc[j] += s->r[si * 18 + j];
            }
            d->a[di] = acc[18] / 8; for (int j = 0; j < 18; j++) d->r[di * 18 + j] = acc[j] / 8;
        }
        nlv++;
    }
    fprintf(stderr, "mips: %d levels, top %d x %d x %d\n", nlv, lv[nlv - 1].nx, lv[nlv - 1].ny, lv[nlv - 1].nz);
    size_t mem = 0; for (int i = 0; i < nlv; i++) mem += (size_t)lv[i].nx * lv[i].ny * lv[i].nz * (F_DIR ? 24 : 19) * 4;
    fprintf(stderr, "volume memory %.0f MB (float, 6 anisotropic faces)\n", mem / 1048576.0);
}

/* trilinear sample of one level at world position; returns opacity, premultiplied radiance for the faces looking toward the cone origin */
static void sample_level(int l, const float *q, const float *dd, float *a, float *rgb) {
    Level *L = &lv[l]; float cs = vox * (float)(1 << l);
    float fx = (q[0] - bb[0]) / cs - 0.5f, fy = (q[1] - bb[1]) / cs - 0.5f, fz = (q[2] - bb[2]) / cs - 0.5f;
    int x0 = (int)floorf(fx), y0 = (int)floorf(fy), z0 = (int)floorf(fz); float tx = fx - x0, ty = fy - y0, tz = fz - z0;
    int fc[3] = {dd[0] < 0 ? 0 : 1, dd[1] < 0 ? 2 : 3, dd[2] < 0 ? 4 : 5};      /* face looking toward the origin = emits along -d: d<0 -> +axis face */
    float w3[3] = {dd[0] * dd[0], dd[1] * dd[1], dd[2] * dd[2]}; if (K_SKIP >= 0) w3[K_SKIP] = 0;
    float A = 0, R[3] = {0, 0, 0};
    for (int c = 0; c < 8; c++) {
        int x = x0 + (c & 1), y = y0 + ((c >> 1) & 1), z = z0 + (c >> 2);
        if (x < 0 || y < 0 || z < 0 || x >= L->nx || y >= L->ny || z >= L->nz) continue;
        float w = ((c & 1) ? tx : 1 - tx) * (((c >> 1) & 1) ? ty : 1 - ty) * ((c >> 2) ? tz : 1 - tz);
        size_t i = vidx(L, x, y, z);
        if (F_DIR) { for (int ax = 0; ax < 3; ax++) A += w * w3[ax] * L->ad[i * 6 + fc[ax]]; } else A += w * L->a[i];
        for (int ax = 0; ax < 3; ax++) for (int ch = 0; ch < 3; ch++) R[ch] += w * w3[ax] * L->r[i * 18 + fc[ax] * 3 + ch];
    }
    *a = A; rgb[0] = R[0]; rgb[1] = R[1]; rgb[2] = R[2];
}

static __thread float K_LOCAL = 0; static float K_AOR = 160.0f;
static __thread float K_SP[3], K_SN[3]; static __thread int K_SAX = -1;   /* originating surface point, normal, dominant axis */
static float cone_t(const float *o, const float *d, float tanHalf, float maxd, float *out, float t0v) {
    float C[3] = {0, 0, 0}, A = 0, AL = 0; float t = t0v * vox;
    while (t < maxd && A < 0.97f) {
        float diam = fmaxf(vox, 2.0f * tanHalf * t);
        float lf = log2f(diam / vox) + K_DLODBIAS; if (lf < 0) lf = 0; if (lf > nlv - 1) lf = (float)(nlv - 1);
        if (K_DFORCE >= 0) lf = (float)(K_DFORCE < nlv ? K_DFORCE : nlv - 1);
        int l0 = (int)floorf(lf), l1 = l0 + 1 < nlv ? l0 + 1 : l0; float fr = lf - l0;
        if (K_DNOLERP) { l0 = (int)floorf(lf + 0.5f); if (l0 > nlv - 1) l0 = nlv - 1; l1 = l0; fr = 0; }
        float q[3] = {o[0] + d[0] * t, o[1] + d[1] * t, o[2] + d[2] * t};
        if (K_DFWD != 0) { float cs0 = vox * (float)(1 << l0); for (int c = 0; c < 3; c++) q[c] += d[c] * K_DFWD * cs0; }
        if (q[0] < bb[0] || q[1] < bb[1] || q[2] < bb[2] || q[0] > bb[3] || q[1] > bb[4] || q[2] > bb[5]) break;
        float a0, a1, r0[3], r1[3];
        sample_level(l0, q, d, &a0, r0); if (l1 != l0) sample_level(l1, q, d, &a1, r1); else { a1 = a0; memcpy(r1, r0, 12); }
        float a = a0 + fr * (a1 - a0), r[3] = {r0[0] + fr * (r1[0] - r0[0]), r0[1] + fr * (r1[1] - r0[1]), r0[2] + fr * (r1[2] - r0[2])};
        float step = K_DSTEPF * diam, vl = vox * (float)(1 << (int)floorf(lf + 0.5f));
        if (a > 1e-6f) {
            float ac = fminf(a, 0.999f), ap = 1.0f - powf(1.0f - ac, step / vl);          /* VCT+: opacity per step */
            if (K_WANTAL && t <= K_AOR) {
                float al = ap;
                if (F_AOSELF && K_SAX >= 0) {   /* near the originating plane: opacity of that plane's own axis does not occlude */
                    float h = (q[0] - K_SP[0]) * K_SN[0] + (q[1] - K_SP[1]) * K_SN[1] + (q[2] - K_SP[2]) * K_SN[2];
                    if (h < 0.5f * diam + vox) {
                        K_SKIP = K_SAX; float b0, b1, tmp[3], tmp2[3]; sample_level(l0, q, d, &b0, tmp); if (l1 != l0) sample_level(l1, q, d, &b1, tmp2); else b1 = b0; K_SKIP = -1;
                        float bb_ = fminf(b0 + fr * (b1 - b0), 0.999f); al = 1.0f - powf(1.0f - bb_, step / vl);
                    }
                }
                float fw = K_AOLAMBDA > 0 ? 1.0f / (1.0f + K_AOLAMBDA * t / 100.0f) : 1.0f;
                AL += (1 - AL) * al * fw;
            }
            float sc = ap / ac;
            for (int c = 0; c < 3; c++) C[c] += (1 - A) * r[c] * sc;
            A += (1 - A) * ap;
        }
        t += step;
    }
    out[0] = C[0]; out[1] = C[1]; out[2] = C[2]; K_LOCAL = AL; return A;
}

static float cone(const float *o, const float *d, float tanHalf, float maxd, float *out) { return cone_t(o, d, tanHalf, maxd, out, K_T0); }
static float aorange = 160.0f;
static void gather(float maxd) {
    int sepAO = F_SINGLE && (K_AONOFF >= 0 || K_AOT0 >= 0);
    const float cw[6] = {0.25f, 0.15f, 0.15f, 0.15f, 0.15f, 0.15f};
    const float th = 0.577f;
    for (int k = 0; k < npg; k++) {
        Page *P = &pg[k]; size_t n = (size_t)P->w * P->h;
#pragma omp parallel for schedule(dynamic, 64)
        for (long o = 0; o < (long)n; o++) {
            if (!P->cov[o]) continue;
            float *p = &P->pos[o * 3], *nn = &P->nrm[o * 3];
            /* tangent frame */
            float a[3] = {fabsf(nn[0]) < 0.9f ? 1.f : 0.f, fabsf(nn[0]) < 0.9f ? 0.f : 1.f, 0.f};
            float t1[3] = {nn[1] * a[2] - nn[2] * a[1], nn[2] * a[0] - nn[0] * a[2], nn[0] * a[1] - nn[1] * a[0]};
            float l1 = sqrtf(t1[0] * t1[0] + t1[1] * t1[1] + t1[2] * t1[2]); for (int c = 0; c < 3; c++) t1[c] /= l1;
            float t2[3] = {nn[1] * t1[2] - nn[2] * t1[1], nn[2] * t1[0] - nn[0] * t1[2], nn[0] * t1[1] - nn[1] * t1[0]};
            float acc[3] = {0, 0, 0}; float aoacc = 0;
            float o3[3] = {p[0] + nn[0] * vox * K_NOFF, p[1] + nn[1] * vox * K_NOFF, p[2] + nn[2] * vox * K_NOFF};
            float aon = K_AONOFF >= 0 ? K_AONOFF : K_NOFF; float oa[3] = {p[0] + nn[0] * vox * aon, p[1] + nn[1] * vox * aon, p[2] + nn[2] * vox * aon};
            for (int j = 0; j < 3; j++) { K_SP[j] = p[j]; K_SN[j] = nn[j]; }
            K_SAX = fabsf(nn[0]) >= fabsf(nn[1]) && fabsf(nn[0]) >= fabsf(nn[2]) ? 0 : fabsf(nn[1]) >= fabsf(nn[2]) ? 1 : 2;
            for (int c = 0; c < 6; c++) {
                float d[3];
                if (c == 0) { d[0] = nn[0]; d[1] = nn[1]; d[2] = nn[2]; }
                else {
                    float ang = (c - 1) * 2.0f * 3.14159265f / 5.0f, s = 0.8660254f, cc = 0.5f;           /* 60 degrees off the normal */
                    for (int j = 0; j < 3; j++) d[j] = cc * nn[j] + s * (cosf(ang) * t1[j] + sinf(ang) * t2[j]);
                }
                float r[3]; K_WANTAL = F_SINGLE && !sepAO; cone_t(o3, d, th, maxd, r, K_T0); K_WANTAL = 0;
                if (F_SINGLE && !sepAO) aoacc += cw[c] * K_LOCAL;
                else if (F_SINGLE) { float ao3[3]; K_WANTAL = 1; cone_t(oa, d, th, aorange, ao3, K_AOT0 >= 0 ? K_AOT0 : K_T0); K_WANTAL = 0; aoacc += cw[c] * K_LOCAL; }
                else { float ao3[3]; float Aao = cone_t(o3, d, th, aorange, ao3, K_T0); aoacc += cw[c] * Aao; }
                for (int j = 0; j < 3; j++) acc[j] += cw[c] * r[j];
            }
            if (F_AOQ && F_SINGLE) {
                aoacc = 0; float ts = sinf(AOQ_TILT * 3.14159265f / 180.f), tc = cosf(AOQ_TILT * 3.14159265f / 180.f);
                for (int c = 0; c <= AOQ_M; c++) {
                    float d[3], tn; float wgt;
                    if (c == 0) { for (int j = 0; j < 3; j++) d[j] = nn[j]; tn = AOQ_TANC; wgt = AOQ_WC; }
                    else { float ang = (c - 1) * 2.0f * 3.14159265f / AOQ_M + AOQ_AZ * 3.14159265f / 180.f; for (int j = 0; j < 3; j++) d[j] = tc * nn[j] + ts * (cosf(ang) * t1[j] + sinf(ang) * t2[j]); tn = AOQ_TANR; wgt = (1.0f - AOQ_WC) / AOQ_M; }
                    float ao3[3]; K_WANTAL = 1; cone_t(oa, d, tn, aorange, ao3, K_AOT0 >= 0 ? K_AOT0 : K_T0); K_WANTAL = 0; aoacc += wgt * K_LOCAL;
                }
            }
            if (K_AOGAMMA != 1.0f) aoacc = 1.0f - powf(fmaxf(1.0f - aoacc, 0.0f), K_AOGAMMA);
            for (int j = 0; j < 3; j++) P->B[o * 3 + j] = acc[j];
            P->AO[o] = 1.0f - aoacc;
        }
    }
}

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage\n"); return 1; }
    if (getenv("VCT_SINGLE")) F_SINGLE = atoi(getenv("VCT_SINGLE"));
    if (getenv("VCT_DIROPAC")) F_DIR = atoi(getenv("VCT_DIROPAC"));
    if (getenv("VCT_INJFRONT")) F_INJ = atoi(getenv("VCT_INJFRONT"));
    if (getenv("VCT_SPLAT")) F_SPLAT = atoi(getenv("VCT_SPLAT"));
    if (getenv("VCT_AOSELF")) F_AOSELF = atoi(getenv("VCT_AOSELF"));
    if (getenv("VCT_AOLAMBDA")) K_AOLAMBDA = atof(getenv("VCT_AOLAMBDA"));
    if (getenv("VCT_NOFF")) K_NOFF = atof(getenv("VCT_NOFF"));
    if (getenv("VCT_AONOFF")) K_AONOFF = atof(getenv("VCT_AONOFF"));
    if (getenv("VCT_AOT0")) K_AOT0 = atof(getenv("VCT_AOT0"));
    if (getenv("VCT_SPOTCUT")) F_SPOTCUT = atoi(getenv("VCT_SPOTCUT"));
    if (getenv("VCT_TYPE_SCALE")) sscanf(getenv("VCT_TYPE_SCALE"), "%f,%f,%f", &K_TSCALE[1], &K_TSCALE[2], &K_TSCALE[3]);
    if (getenv("VCT_DBG_LEVEL")) K_DFORCE = atoi(getenv("VCT_DBG_LEVEL"));
    if (getenv("VCT_DBG_NOLERP")) K_DNOLERP = atoi(getenv("VCT_DBG_NOLERP"));
    if (getenv("VCT_DBG_LODBIAS")) K_DLODBIAS = atof(getenv("VCT_DBG_LODBIAS"));
    if (getenv("VCT_LODBIAS")) K_DLODBIAS = atof(getenv("VCT_LODBIAS"));   /* candidate setting: -1 (finer mip choice, removes the coarse-cell back leakage) */
    if (getenv("VCT_DBG_STEPF")) K_DSTEPF = atof(getenv("VCT_DBG_STEPF"));
    if (getenv("VCT_DBG_FWD")) K_DFWD = atof(getenv("VCT_DBG_FWD"));
    if (getenv("VCT_DBG_PERP")) K_DPERP = atoi(getenv("VCT_DBG_PERP"));
    if (getenv("VCT_AOQ")) { F_AOQ = 1; float az = 0; sscanf(getenv("VCT_AOQ"), "%d,%f,%f,%f,%f,%f", &AOQ_M, &AOQ_TILT, &AOQ_TANR, &AOQ_TANC, &AOQ_WC, &az); AOQ_AZ = az; }
    if (getenv("VCT_AOGAMMA")) K_AOGAMMA = atof(getenv("VCT_AOGAMMA"));
    if (getenv("VCT_T0")) K_T0 = atof(getenv("VCT_T0"));
    if (getenv("VCT_SPOT")) F_SPOT = atoi(getenv("VCT_SPOT"));
    float albedo = argc > 4 ? atof(argv[4]) : 0.4f, maxd = argc > 5 ? atof(argv[5]) : 1500.f;
    if (argc > 3) vox = atof(argv[3]); if (argc > 6) { aorange = atof(argv[6]); K_AOR = aorange; }
    FILE *f = fopen(argv[1], "rb"); char mg[4]; if (fread(mg, 1, 4, f) != 4 || memcmp(mg, "VCT1", 4)) return 2;
    int32_t hd[3]; fread(bb, 4, 6, f); fread(hd, 4, 3, f); ntri = hd[0]; nlight = hd[1]; npg = hd[2];
    for (int k = 0; k < npg; k++) { int32_t d[2]; fread(d, 4, 2, f); pg[k].w = d[0]; pg[k].h = d[1]; }
    for (int k = 0; k < npg; k++) { int32_t d[2]; fread(d, 4, 2, f); pg[k].mw = d[0]; pg[k].mh = d[1]; pg[k].mask = d[0] ? malloc((size_t)d[0] * d[1]) : NULL; if (d[0]) fread(pg[k].mask, 1, (size_t)d[0] * d[1], f); }
    lights = malloc(sizeof(Light) * nlight); fread(lights, sizeof(Light), nlight, f);
    tris = malloc(sizeof(Tri) * ntri); fread(tris, sizeof(Tri), ntri, f); fclose(f);
    fprintf(stderr, "tris %d lights %d voxel %.0f albedo %.2f maxdist %.0f\n", ntri, nlight, vox, albedo, maxd);
    raster(); direct(); if (getenv("VCT_DSTATS")) direct_stats(); voxelise(albedo); gather(maxd);
    f = fopen(argv[2], "wb");
    for (int k = 0; k < npg; k++) {
        size_t n = (size_t)pg[k].w * pg[k].h; int32_t d[2] = {pg[k].w, pg[k].h}; fwrite(d, 4, 2, f);
        fwrite(pg[k].D, 4, n * 3, f); fwrite(pg[k].B, 4, n * 3, f); fwrite(pg[k].cov, 1, n, f); fwrite(pg[k].AO, 4, n, f);
    }
    fclose(f);
    return 0;
}

/* T10: back-side leakage / mip dilution investigation (PC-side synthetic). Isolated wall x=0 emitting +x (D=10, albedo 1, 400x400),
 * cone readings of the red radiance. front = probe at +b looking -x at the wall; away = probe at -b looking -x with the wall BEHIND it (must read 0);
 * toward-back = probe at -b looking +x at the wall's back (must read 0). Leak % = away / front. Env: VCT_* flags and VCT_DBG_* diagnostics. */
#define main vct_main
#include "../vct_bake.c"
#undef main
static void quadw(Tri *t, float *a, float *b, float *c, float *d, float *n) {
    float *v[4] = {a, b, c, d}; int idx[6] = {0, 1, 2, 0, 2, 3};
    for (int k = 0; k < 2; k++) for (int i = 0; i < 3; i++) { memcpy(t[k].p[i], v[idx[k * 3 + i]], 12); memcpy(t[k].n[i], n, 12); t[k].uv[i][0] = 0.5f; t[k].uv[i][1] = 0.5f; t[k].page = 0; t[k].light = 0; }
}
static int ONLY2 = 0;
static void build(float sep, float half) { /* sep<0: single wall at x=0; else walls at -sep/2 (emit +x) and +sep/2 (emit -x) */
    for (int l = 0; l < nlv; l++) { free(lv[l].a); free(lv[l].r); if (lv[l].ad) free(lv[l].ad); lv[l].ad = 0; } nlv = 0;
    int nw = sep < 0 ? 1 : 2; ntri = 2 * nw; if (ONLY2) { nw = 1; ntri = 2; } nlight = 0; npg = 1; tris = calloc(ntri, sizeof(Tri));
    bb[0] = bb[1] = bb[2] = -400; bb[3] = bb[4] = bb[5] = 400; vox = 20; pg[0].w = pg[0].h = 8; pg[0].D = calloc(8 * 8 * 3, 4); for (int i = 0; i < 64; i++) pg[0].D[i * 3] = 10;
    float x0 = sep < 0 ? 0 : -sep / 2, h = half;
    if (!ONLY2) { float a[3] = {x0, -h, -h}, b[3] = {x0, h, -h}, c[3] = {x0, h, h}, d[3] = {x0, -h, h}, n[3] = {1, 0, 0}; quadw(tris, a, b, c, d, n); }
    if (nw == 2 || ONLY2) { float x1 = sep / 2; float *tw = ONLY2 ? tris : tris + 2; float a[3] = {x1, -h, -h}, b[3] = {x1, h, -h}, c[3] = {x1, h, h}, d[3] = {x1, -h, h}, n[3] = {-1, 0, 0}; quadw(tw, a, b, c, d, n); }
    voxelise(1.0f);
}
static float rd(float x, float dir, float tanh_) { float o[3] = {x, 0, 0}, d[3] = {dir, 0, 0}, r[3]; cone(o, d, tanh_, 900, r); return r[0]; }
int main(void) {
#define ENV(n, var, conv) if (getenv(n)) var = conv(getenv(n))
    ENV("VCT_DIROPAC", F_DIR, atoi); ENV("VCT_INJFRONT", F_INJ, atoi); ENV("VCT_SPLAT", F_SPLAT, atoi);
    ENV("VCT_DBG_LEVEL", K_DFORCE, atoi); ENV("VCT_LODBIAS", K_DLODBIAS, atof); ENV("VCT_DBG_NOLERP", K_DNOLERP, atoi); ENV("VCT_DBG_LODBIAS", K_DLODBIAS, atof); ENV("VCT_DBG_STEPF", K_DSTEPF, atof); ENV("VCT_DBG_FWD", K_DFWD, atof); ENV("VCT_DBG_PERP", K_DPERP, atoi);
    float bs[7] = {40, 60, 100, 160, 240, 320, 400}; float TH = 0.577f; float tans[2] = {0.577f, 0.2f};
    for (int ti = 0; ti < 2; ti++) for (int hi = 0; hi < 2; hi++) {
        float half = hi ? 100 : 300; build(-1, half);
        printf("single wall half-size %.0f, cone tan %.2f | b:", half, tans[ti]);
        for (int i = 0; i < 7; i++) printf(" %4.0f", bs[i]); printf("\n  front reading :");
        float fr[7]; for (int i = 0; i < 7; i++) { fr[i] = rd(bs[i], -1, tans[ti]); printf(" %4.2f", fr[i]); }
        printf("\n  away leak %%    :"); for (int i = 0; i < 7; i++) printf(" %4.1f", 100 * rd(-bs[i], -1, tans[ti]) / (fr[i] > 1e-6f ? fr[i] : 1)); 
        printf("\n  toward-back %% :"); for (int i = 0; i < 7; i++) printf(" %4.1f", 100 * rd(-bs[i], 1, tans[ti]) / (fr[i] > 1e-6f ? fr[i] : 1)); printf("\n");
    }
    (void)TH;
    printf("wall pair separation sweep (400x400 walls, probe at midpoint looking +x at the -x-emitting wall, cone tan 0.577); ideal: independent of separation\n");
    float seps[6] = {40, 80, 120, 200, 400, 600}; for (int i = 0; i < 6; i++) { build(seps[i], 300); printf("  sep %3.0f: reading %.2f\n", seps[i], rd(0, 1, 0.577f)); }
    /* wall (emitting -x) at xw swept through grid phases; probe b behind it looking away vs probe b in front looking at it */
    { float xws[8] = {0, 20, 30, 50, 70, 100, 130, 170}; float bsw[3] = {60, 100, 160};
      for (int j = 0; j < 3; j++) { double mx = 0, sm = 0; int n = 0; float worst = 0;
        for (int i = 0; i < 8; i++) { ONLY2 = 1; build(2 * xws[i], 200); float away = rd(xws[i] + bsw[j], 1, 0.577f), front = rd(xws[i] - bsw[j], 1, 0.577f); float lk = 100 * away / (front > 1e-6f ? front : 1); sm += lk; n++; if (lk > mx) { mx = lk; worst = xws[i]; } }
        printf("LEAK b=%3.0f: mean %.1f%% max %.1f%% (wall at x=%.0f) over 8 wall positions\n", bsw[j], sm / n, mx, worst); } }
    return 0;
}

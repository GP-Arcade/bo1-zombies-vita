/* T5: AO on synthetic scenes vs a Monte Carlo cosine-weighted ground truth, for the audit copy's offset / distance-weight knobs.
 * Scenes: open floor (truth AO=1), floor + wall at distance x, floor in a corner. Build: gcc -O2 -fopenmp -o t5 t5_ao.c -lm */
#define main vct_main
#include "../vct_bake.c"
#undef main
static float rnd(void) { return rand() / (float)RAND_MAX; }
/* truth: fraction of cosine-weighted hemisphere (normal +z) that hits a wall plane x=0 (x<0 side) and/or y=0 within R */
static float truth(float px, float py, int wallx, int wally, float R, float H) {
    int n = 200000, hit = 0; srand(1);
    for (int i = 0; i < n; i++) {
        float u1 = rnd(), u2 = rnd(), r = sqrtf(u1), ph = 6.2831853f * u2; float dx = r * cosf(ph), dy = r * sinf(ph), dz = sqrtf(fmaxf(0, 1 - u1));
        int h = 0;
        if (wallx && dx < 0) { float t = -px / dx; if (t <= R && dz * t <= H && py + dy * t > -400 && py + dy * t < 400) h = 1; }
        if (wally && dy < 0) { float t = -py / dy; if (t <= R && dz * t <= H) h = 1; }
        hit += h;
    }
    return (float)hit / n;
}
static void build(int wallx, int wally) {
    bb[0] = bb[1] = -400; bb[2] = -100; bb[3] = bb[4] = 400; bb[5] = 500; vox = getenv("T_VOX") ? atof(getenv("T_VOX")) : 20; nlv = 0; npg = 1; nlight = 0;
    int nt = 2 + 2 * wallx + 2 * wally; ntri = nt; tris = calloc(nt, sizeof(Tri)); int k = 0;
    float F[4][3] = {{-400, -400, 0}, {400, -400, 0}, {400, 400, 0}, {-400, 400, 0}}, nz[3] = {0, 0, 1};
    int ix[6] = {0, 1, 2, 0, 2, 3};
    for (int q = 0; q < 2; q++) { for (int i = 0; i < 3; i++) { memcpy(tris[k].p[i], F[ix[q * 3 + i]], 12); memcpy(tris[k].n[i], nz, 12); tris[k].uv[i][0] = tris[k].uv[i][1] = 0.5f; } tris[k].page = 0; tris[k].light = 0; k++; }
    if (wallx) { float W[4][3] = {{0, -400, 0}, {0, 400, 0}, {0, 400, 400}, {0, -400, 400}}, n[3] = {1, 0, 0}; for (int q = 0; q < 2; q++) { for (int i = 0; i < 3; i++) { memcpy(tris[k].p[i], W[ix[q * 3 + i]], 12); memcpy(tris[k].n[i], n, 12); tris[k].uv[i][0] = tris[k].uv[i][1] = 0.5f; } tris[k].page = 0; k++; } }
    if (wally) { float W[4][3] = {{-400, 0, 0}, {400, 0, 0}, {400, 0, 400}, {-400, 0, 400}}, n[3] = {0, 1, 0}; for (int q = 0; q < 2; q++) { for (int i = 0; i < 3; i++) { memcpy(tris[k].p[i], W[ix[q * 3 + i]], 12); memcpy(tris[k].n[i], n, 12); tris[k].uv[i][0] = tris[k].uv[i][1] = 0.5f; } tris[k].page = 0; k++; } }
}
static void run(const char *name, int wallx, int wally, float *xs, float *ys, int np, float noff, float t0, int single, float lam) {
    build(wallx, wally); pg[0].w = np; pg[0].h = 1; size_t n = np;
    pg[0].D = calloc(8 * 8 * 3, 4); /* voxelise indexes D by texel of uv 0.5: needs a w x h page */
    float *Dsave = pg[0].D; pg[0].D = calloc(n * 3, 4); free(Dsave);
    voxelise(0.4f);
    pg[0].pos = calloc(n * 3, 4); pg[0].nrm = calloc(n * 3, 4); pg[0].cov = calloc(n, 1); pg[0].B = calloc(n * 3, 4); pg[0].AO = calloc(n, 4);
    for (int i = 0; i < np; i++) { pg[0].pos[i * 3] = xs[i]; pg[0].pos[i * 3 + 1] = ys[i]; pg[0].pos[i * 3 + 2] = 0; pg[0].nrm[i * 3 + 2] = 1; pg[0].cov[i] = 1; }
    K_NOFF = noff; K_T0 = t0; F_SINGLE = single; K_AOLAMBDA = lam; npg = 1; aorange = 160; K_AOR = 160;
    gather(1500);
    printf("%-34s noff %.2f t0 %.2f single %d lambda %.1f |", name, noff, t0, single, lam);
    for (int i = 0; i < np; i++) { float tr = truth(xs[i], ys[i], wallx, wally, 160, 400); printf("  x=%3.0f: AO-occl %.2f (truth %.2f)", xs[i], 1 - pg[0].AO[i], tr); }
    printf("\n");
}
int main(void) {
    if (getenv("VCT_DIROPAC")) F_DIR = atoi(getenv("VCT_DIROPAC"));
    if (getenv("VCT_INJFRONT")) F_INJ = atoi(getenv("VCT_INJFRONT"));
    if (getenv("VCT_AOQ")) { F_AOQ = 1; float az = 0; sscanf(getenv("VCT_AOQ"), "%d,%f,%f,%f,%f,%f", &AOQ_M, &AOQ_TILT, &AOQ_TANR, &AOQ_TANC, &AOQ_WC, &az); AOQ_AZ = az; }
    if (getenv("VCT_DBG_LODBIAS")) K_DLODBIAS = atof(getenv("VCT_DBG_LODBIAS")); if (getenv("VCT_LODBIAS")) K_DLODBIAS = atof(getenv("VCT_LODBIAS"));
    if (getenv("VCT_AOGAMMA")) K_AOGAMMA = atof(getenv("VCT_AOGAMMA"));
    if (getenv("VCT_AOSELF")) F_AOSELF = atoi(getenv("VCT_AOSELF"));
    if (getenv("VCT_SPLAT")) F_SPLAT = atoi(getenv("VCT_SPLAT"));
    float xs[5] = {10, 30, 60, 100, 150}, y0[5] = {0, 0, 0, 0, 0};
    float cx[5] = {30, 30, 30, 30, 30}, cy[5] = {10, 30, 60, 100, 150};
    float noff[4] = {0.9f, 0.5f, 0.5f, 0.75f}, t0[4] = {1.0f, 0.25f, 0.5f, 0.25f};
    float ox[1] = {0}, oy[1] = {0}; float ex[3] = {200, 100, -100}, ey[3] = {200, -100, 100};
    printf("== open floor: truth occlusion 0 (anything above 0 is the floor occluding itself)\n");
    for (int c = 0; c < 4; c++) run("open floor", 0, 0, ex, ey, 3, noff[c], t0[c], 1, 0);
    printf("== floor next to a wall at x=0, distance x, range 160\n");
    for (int c = 0; c < 4; c++) run("wall", 1, 0, xs, y0, 5, noff[c], t0[c], 1, 0);
    run("wall, distance weighting", 1, 0, xs, y0, 5, 0.5f, 0.25f, 1, 1.0f);
    run("wall, distance weighting x3", 1, 0, xs, y0, 5, 0.5f, 0.25f, 1, 3.0f);
    printf("== corner: probe at x=30, distance y from the second wall\n");
    for (int c = 0; c < 4; c++) run("corner", 1, 1, cx, cy, 5, noff[c], t0[c], 1, 0);
    (void)ox; (void)oy;
    return 0;
}

/* T9: bounce calibration in a closed box room against a Monte Carlo one-bounce reference (PC-side, synthetic).
 * One wall (or none) carries direct light D = 10 (red); albedo 0.4; every other wall D = 0. Probes sit on the walls with inward
 * normals. Reference light at a probe = cosine-weighted mean over the hemisphere of albedo * D(wall hit) (exact one-bounce incident light in the
 * same units as D). The baker's B should equal it if the injection/cone units are right; the fit slope is the scale_b that makes them agree.
 * Env flags as vct_bake.c (VCT_DIROPAC, VCT_INJFRONT, VCT_SPLAT, VCT_NOFF, VCT_T0). Build: gcc -O2 -fopenmp -w -o t9 t9_bounce_room.c -lm */
#define main vct_main
#include "../vct_bake.c"
#undef main
static float rnd(void) { return rand() / (float)RAND_MAX; }
static void quadw(Tri *t, float *a, float *b, float *c, float *d, float *n, int wall) {
    float *v[4] = {a, b, c, d}; int idx[6] = {0, 1, 2, 0, 2, 3};
    for (int k = 0; k < 2; k++) for (int i = 0; i < 3; i++) { memcpy(t[k].p[i], v[idx[k * 3 + i]], 12); memcpy(t[k].n[i], n, 12); t[k].uv[i][0] = (wall + 0.5f) / 8; t[k].uv[i][1] = 0.5f; t[k].page = 0; t[k].light = 0; }
}
static float Dwall[6];
/* exit wall of a ray inside the box of half size H: walls 0:-x 1:+x 2:-y 3:+y 4:-z 5:+z */
static int hitwall(const float *p, const float *d, float H) {
    float best = 1e30f; int w = -1;
    for (int ax = 0; ax < 3; ax++) { if (fabsf(d[ax]) < 1e-9f) continue; float tp = ((d[ax] > 0 ? H : -H) - p[ax]) / d[ax]; if (tp > 1e-4f && tp < best) { best = tp; w = ax * 2 + (d[ax] > 0); } }
    return w;
}
static void run(float H, int litwall, const char *nm, double *sxy, double *sxx, double *sx, double *sy, double *syy, int *cnt, int quiet) {
    ntri = 12; nlight = 0; npg = 1; tris = calloc(12, sizeof(Tri));
    for (int l = 0; l < nlv; l++) { free(lv[l].a); free(lv[l].r); if (lv[l].ad) free(lv[l].ad); lv[l].ad = 0; } nlv = 0;
    bb[0] = bb[1] = bb[2] = -400; bb[3] = bb[4] = bb[5] = 400; vox = getenv("T_VOX") ? atof(getenv("T_VOX")) : 20;
    float h = H;
    float W[6][4][3] = {
        {{-h,-h,-h},{-h,h,-h},{-h,h,h},{-h,-h,h}}, {{h,-h,-h},{h,h,-h},{h,h,h},{h,-h,h}},
        {{-h,-h,-h},{h,-h,-h},{h,-h,h},{-h,-h,h}}, {{-h,h,-h},{h,h,-h},{h,h,h},{-h,h,h}},
        {{-h,-h,-h},{h,-h,-h},{h,h,-h},{-h,h,-h}}, {{-h,-h,h},{h,-h,h},{h,h,h},{-h,h,h}}};
    float N[6][3] = {{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
    pg[0].w = pg[0].h = 8; pg[0].D = calloc(8 * 8 * 3, 4);
    for (int w = 0; w < 6; w++) { quadw(tris + 2 * w, W[w][0], W[w][1], W[w][2], W[w][3], N[w], w); Dwall[w] = (w == litwall) ? 10.f : 0.f; pg[0].D[(4 * 8 + w) * 3] = Dwall[w]; }
    voxelise(0.4f);
    /* probes: on every wall, 5 points (centre + 4 off-centre at 0.5 H), pushed nothing: gather offsets along the normal itself */
    int np = 0; float pp[6 * 5][3], pn[6 * 5][3];
    for (int w = 0; w < 6; w++) { int ax = w / 2; int a1 = (ax + 1) % 3, a2 = (ax + 2) % 3; float uv[5][2] = {{0,0},{.5f,.5f},{-.5f,.5f},{.5f,-.5f},{-.5f,-.5f}};
        for (int k = 0; k < 5; k++) { pp[np][ax] = (w & 1) ? h : -h; pp[np][a1] = uv[k][0] * h; pp[np][a2] = uv[k][1] * h; for (int c = 0; c < 3; c++) pn[np][c] = N[w][c]; np++; } }
    pg[0].w = np; pg[0].h = 1; size_t n = np;
    pg[0].pos = calloc(n * 3, 4); pg[0].nrm = calloc(n * 3, 4); pg[0].cov = calloc(n, 1); pg[0].B = calloc(n * 3, 4); pg[0].AO = calloc(n, 4);
    for (int i = 0; i < np; i++) { for (int c = 0; c < 3; c++) { pg[0].pos[i * 3 + c] = pp[i][c]; pg[0].nrm[i * 3 + c] = pn[i][c]; } pg[0].cov[i] = 1; }
    gather(1500);
    if (!quiet) printf("%s (half-size %.0f, lit wall %d):\n", nm, H, litwall);
    for (int w = 0; w < 6; w++) {
        double ref[5], got[5];
        for (int k = 0; k < 5; k++) { int i = w * 5 + k; float* p = pp[i]; float *nn = pn[i]; srand(7 + i);
            float a[3] = {fabsf(nn[0]) < 0.9f ? 1.f : 0.f, fabsf(nn[0]) < 0.9f ? 0.f : 1.f, 0.f};
            float t1[3] = {nn[1] * a[2] - nn[2] * a[1], nn[2] * a[0] - nn[0] * a[2], nn[0] * a[1] - nn[1] * a[0]}; float l1 = sqrtf(t1[0]*t1[0] + t1[1]*t1[1] + t1[2]*t1[2]); for (int c = 0; c < 3; c++) t1[c] /= l1;
            float t2[3] = {nn[1] * t1[2] - nn[2] * t1[1], nn[2] * t1[0] - nn[0] * t1[2], nn[0] * t1[1] - nn[1] * t1[0]};
            int ns = 60000; double acc = 0;
            for (int s = 0; s < ns; s++) { float u1 = rnd(), u2 = rnd(), r = sqrtf(u1), ph = 6.2831853f * u2, lx = r * cosf(ph), ly = r * sinf(ph), lz = sqrtf(fmaxf(0, 1 - u1)); float d[3]; for (int c = 0; c < 3; c++) d[c] = lx * t1[c] + ly * t2[c] + lz * nn[c]; int hw = hitwall(p, d, h); if (hw >= 0) acc += 0.4 * Dwall[hw]; }
            ref[k] = acc / ns; got[k] = pg[0].B[i * 3];
            *sxy += ref[k] * got[k]; *sxx += ref[k] * ref[k]; *sx += ref[k]; *sy += got[k]; *syy += got[k] * got[k]; (*cnt)++;
        }
        if (!quiet) printf("  wall %d: MC ref %.3f %.3f %.3f %.3f %.3f | baker B %.3f %.3f %.3f %.3f %.3f\n", w, ref[0], ref[1], ref[2], ref[3], ref[4], got[0], got[1], got[2], got[3], got[4]);
    }
}
int main(void) {
    if (getenv("VCT_DIROPAC")) F_DIR = atoi(getenv("VCT_DIROPAC")); if (getenv("VCT_INJFRONT")) F_INJ = atoi(getenv("VCT_INJFRONT")); if (getenv("VCT_SPLAT")) F_SPLAT = atoi(getenv("VCT_SPLAT"));
    if (getenv("VCT_DBG_NOLERP")) K_DNOLERP = atoi(getenv("VCT_DBG_NOLERP")); if (getenv("VCT_DBG_LODBIAS")) K_DLODBIAS = atof(getenv("VCT_DBG_LODBIAS")); if (getenv("VCT_LODBIAS")) K_DLODBIAS = atof(getenv("VCT_LODBIAS")); if (getenv("VCT_DBG_FWD")) K_DFWD = atof(getenv("VCT_DBG_FWD")); if (getenv("VCT_DBG_STEPF")) K_DSTEPF = atof(getenv("VCT_DBG_STEPF"));
    if (getenv("VCT_NOFF")) K_NOFF = atof(getenv("VCT_NOFF")); if (getenv("VCT_T0")) K_T0 = atof(getenv("VCT_T0"));
    double sxy = 0, sxx = 0, sx = 0, sy = 0, syy = 0; int cnt = 0;
    float Hs[4] = {80, 150, 225, 300}; int onlyH = getenv("T9_H") ? atoi(getenv("T9_H")) : 0; int quiet = getenv("T9_QUIET") != 0;
    for (int hi = 0; hi < 4; hi++) { if (onlyH && (int)Hs[hi] != onlyH) continue; for (int lw = 0; lw < 6; lw += 2) run(Hs[hi], lw, "room", &sxy, &sxx, &sx, &sy, &syy, &cnt, quiet); }
    if (!onlyH) run(300, -1, "light OFF room", &sxy, &sxx, &sx, &sy, &syy, &cnt, quiet);
    double slope = sxy / sxx; double cov = sxy / cnt - sx / cnt * sy / cnt, vx = sxx / cnt - sx / cnt * sx / cnt, vy = syy / cnt - sy / cnt * sy / cnt;
    printf("FIT over %d probes: best scale_b (MC = scale * B) = %.3f  [B/MC slope %.3f], correlation %.3f\n", cnt, sxy > 0 ? sxx / sxy : 0, slope, cov / sqrt(vx * vy + 1e-12));
    return 0;
}

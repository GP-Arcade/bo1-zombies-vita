/* T7: voxel-phase / energy / parallel-wall validation of the baker (vct_bake.c #included, main renamed).
 * Env: VCT_DIROPAC, VCT_INJFRONT, VCT_SPLAT. PC-side synthetic scenes only.
 * Build: gcc -O2 -w -o t7 t7_phase.c -lm */
#define main vct_main
#include "../vct_bake.c"
#undef main
static void quadn(Tri *t, float *a, float *b, float *c, float *d, float *n) {
    float *v[4] = {a, b, c, d}; int idx[6] = {0, 1, 2, 0, 2, 3};
    for (int k = 0; k < 2; k++) for (int i = 0; i < 3; i++) { memcpy(t[k].p[i], v[idx[k * 3 + i]], 12); memcpy(t[k].n[i], n, 12); t[k].uv[i][0] = 0.5f; t[k].uv[i][1] = 0.5f; t[k].page = 0; t[k].light = 0; }
}
static void begin(int ntr) {
    for (int l = 0; l < nlv; l++) { free(lv[l].a); free(lv[l].r); if (lv[l].ad) free(lv[l].ad); lv[l].ad = 0; }
    bb[0] = bb[1] = bb[2] = -400; bb[3] = bb[4] = bb[5] = 400; vox = 20; nlv = 0; npg = 1; ntri = ntr; nlight = 0;
    pg[0].w = pg[0].h = 8; pg[0].D = calloc(8 * 8 * 3, 4); tris = calloc(ntr, sizeof(Tri));
    for (int i = 0; i < 64; i++) pg[0].D[i * 3] = 10;
}
/* sum of scalar area fraction, sum over voxels of directional opacity along x (face +x), thickness in voxels along x through the wall centre,
   opacity of a ray through the centre column at level 0, and level-0 premultiplied red summed */
static void metrics(const char *name) {
    Level *L = &lv[0]; double sa = 0, sad = 0, sr = 0; int nx = L->nx, ny = L->ny, nz = L->nz;
    for (int z = 0; z < nz; z++) for (int y = 0; y < ny; y++) for (int x = 0; x < nx; x++) { size_t i = vidx(L, x, y, z); sa += L->a[i];
        if (F_DIR) sad += L->ad[i * 6 + 1]; sr += L->r[i * 18] + L->r[i * 18 + 3]; }
    int th = 0; double T = 1; int cy = ny / 2, cz = nz / 2;
    for (int x = 0; x < nx; x++) { size_t i = vidx(L, x, cy, cz); float a = F_DIR ? L->ad[i * 6 + 1] : L->a[i]; if (a > 0.01f) th++; T *= 1 - a; }
    printf("%-26s sum_a %7.2f sum_ad(+x) %7.2f sum_r(+x face) %8.1f | thickness %d vox, level0 ray opacity %.3f\n", name, sa, sad, sr, th, 1 - T);
}
int main(void) {
    if (getenv("VCT_DIROPAC")) F_DIR = atoi(getenv("VCT_DIROPAC"));
    if (getenv("VCT_INJFRONT")) F_INJ = atoi(getenv("VCT_INJFRONT"));
    if (getenv("VCT_SPLAT")) F_SPLAT = atoi(getenv("VCT_SPLAT"));
    fprintf(stderr, "flags DIR %d INJ %d SPLAT %d\n", F_DIR, F_INJ, F_SPLAT);
    printf("== P1 wall (x=off, 400x400 = 1.00 expected sum_a 400 voxel areas) translated in x through a full voxel in 2.5-unit steps\n");
    for (float off = 0; off <= 20; off += 2.5f) {
        begin(2); float a[3] = {off, -200, -200}, b[3] = {off, 200, -200}, c[3] = {off, 200, 200}, d[3] = {off, -200, 200}, n[3] = {1, 0, 0}; quadn(tris, a, b, c, d, n);
        voxelise(1.0f); char nm[32]; sprintf(nm, "x offset %.1f", off); metrics(nm);
    }
    printf("== P2 cone readings (front probe 60 units in front, cone toward wall, wide 0.577) vs offset; ideal: constant\n");
    for (float off = 0; off <= 20; off += 5) {
        begin(2); float a[3] = {off, -200, -200}, b[3] = {off, 200, -200}, c[3] = {off, 200, 200}, d[3] = {off, -200, 200}, n[3] = {1, 0, 0}; quadn(tris, a, b, c, d, n);
        voxelise(1.0f); float o[3] = {off + 60, 0, 0}, dd[3] = {-1, 0, 0}, r[3]; float A = cone(o, dd, 0.577f, 500, r);
        float o2[3] = {off - 60, 0, 0}, d2[3] = {1, 0, 0}, r2[3]; float A2 = cone(o2, d2, 0.577f, 500, r2);
        printf("offset %5.1f front: rgb %.2f a %.2f | back: rgb %.2f a %.2f\n", off, r[0], A, r2[0], A2);
    }
    printf("== P3 parallel walls x=-100 (faces +x, D=10) and x=+100 (faces -x, D=10) 200 apart; wall pairs shifted by offset\n");
    for (float off = 0; off <= 10; off += 5) {
        begin(4);
        { float a[3] = {-100 + off, -200, -200}, b[3] = {-100 + off, 200, -200}, c[3] = {-100 + off, 200, 200}, d[3] = {-100 + off, -200, 200}, n[3] = {1, 0, 0}; quadn(tris, a, b, c, d, n); }
        { float a[3] = {100 + off, -200, -200}, b[3] = {100 + off, 200, -200}, c[3] = {100 + off, 200, 200}, d[3] = {100 + off, -200, 200}, n[3] = {-1, 0, 0}; quadn(tris + 2, a, b, c, d, n); }
        voxelise(1.0f);
        float o[3] = {off, 0, 0}, dp[3] = {1, 0, 0}, dm[3] = {-1, 0, 0}, r[3], r2[3]; float A = cone(o, dp, 0.577f, 500, r), A2 = cone(o, dm, 0.577f, 500, r2);
        float ob[3] = {off + 160, 0, 0}, rb[3]; float Ab = cone(ob, dp, 0.577f, 500, rb); /* behind the +x wall looking away: must see nothing */
        printf("offset %4.1f centre: +x cone rgb %.2f a %.2f | -x cone rgb %.2f a %.2f | behind far wall looking out: rgb %.2f a %.2f\n", off, r[0], A, r2[0], A2, rb[0], Ab);
        if (off == 0) {
            printf("  per-level dump at centre column (y=z=0), levels 0..%d, lines: x cell, six ad [-x +x -y +y -z +z], red premult of -x/+x faces\n", nlv - 1);
            for (int l = 0; l < nlv; l++) { Level *L = &lv[l]; float cs = vox * (1 << l); int y = (int)((0 - bb[1]) / cs), z = (int)((0 - bb[2]) / cs);
                double mx = 0, sm = 0; int nn = 0; for (int x = 0; x < L->nx; x++) { size_t i = vidx(L, x, y, z); double v = F_DIR ? L->ad[i*6+1] + L->ad[i*6] : L->a[i]; if (v > 1e-4) { nn++; sm += v; if (v > mx) mx = v; } }
                printf("  level %d: occupied cells along x %d, sum ad(+x,-x) %.3f, max %.3f\n", l, nn, sm, mx); }
        }
    }
    printf("== P4 45-degree wall repeated, translated along its normal by half-voxel steps\n");
    for (float off = 0; off <= 14; off += 3.5f) {
        begin(2); float n[3] = {0.7071f, 0.7071f, 0}; float s = off / 1.4142f; float a[3] = {-250 + s, 250 + s, -300}, b[3] = {250 + s, -250 + s, -300}, c[3] = {250 + s, -250 + s, 300}, d[3] = {-250 + s, 250 + s, 300}; quadn(tris, a, b, c, d, n);
        voxelise(1.0f); float o[3] = {42.4f + s, 42.4f + s, 0}, dd[3] = {-0.7071f, -0.7071f, 0}, r[3]; float A = cone(o, dd, 0.577f, 500, r);
        float o2[3] = {-42.4f + s, -42.4f + s, 0}, d2[3] = {0.7071f, 0.7071f, 0}, r2[3]; float A2 = cone(o2, d2, 0.577f, 500, r2);
        printf("normal offset %5.1f front: rgb %.2f a %.2f | back: rgb %.2f a %.2f\n", off, r[0], A, r2[0], A2);
    }
    return 0;
}

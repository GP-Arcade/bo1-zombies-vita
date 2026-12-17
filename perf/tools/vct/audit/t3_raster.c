/* T3: audit of the lightmap rasteriser's texel -> triangle assignment (reads scene.bin, writes nothing the baker uses).
 * Per texel: is the centre inside a triangle (dist 0) or only within 0.8 texel of one? how many distinct surfaces (UV charts)
 * lie within 0.8 texel, and do they sit far apart in the world? Usage: t3_raster scene.bin surf.i32 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
typedef struct { float p[3][3], uv[3][2], n[3][3]; int16_t page, light; } Tri;
#define K 6
typedef struct { float best; int bsurf; int ns; int surf[K]; float pos[K][3]; float nrm[K][3]; int inside; } T;
int main(int argc, char **argv) {
    FILE *f = fopen(argv[1], "rb"); char mg[4]; fread(mg, 1, 4, f); float bb[6]; int32_t hd[3]; fread(bb, 4, 6, f); fread(hd, 4, 3, f);
    int ntri = hd[0], nl = hd[1], npg = hd[2]; int dims[8][2], md[8][2];
    for (int k = 0; k < npg; k++) fread(dims[k], 4, 2, f);
    for (int k = 0; k < npg; k++) { fread(md[k], 4, 2, f); fseek(f, (long)md[k][0] * md[k][1], SEEK_CUR); }
    fseek(f, nl * 52, SEEK_CUR);
    Tri *tris = malloc(sizeof(Tri) * ntri); fread(tris, sizeof(Tri), ntri, f); fclose(f);
    int32_t *sid = malloc(4L * ntri); f = fopen(argv[2], "rb"); fread(sid, 4, ntri, f); fclose(f);
    for (int k = 0; k < npg; k++) {
        int W = dims[k][0], H = dims[k][1]; T *g = calloc((size_t)W * H, sizeof(T)); for (size_t i = 0; i < (size_t)W * H; i++) g[i].best = 1e9f;
        for (int t = 0; t < ntri; t++) {
            Tri *Tr = &tris[t]; if (Tr->page != k) continue;
            float x[3], y[3]; for (int i = 0; i < 3; i++) { x[i] = Tr->uv[i][0] * W; y[i] = Tr->uv[i][1] * H; }
            float det = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2]); if (fabsf(det) < 1e-6f) continue;
            int x0 = (int)floorf(fminf(x[0], fminf(x[1], x[2])) - 0.5f), x1 = (int)ceilf(fmaxf(x[0], fmaxf(x[1], x[2])) + 0.5f);
            int y0 = (int)floorf(fminf(y[0], fminf(y[1], y[2])) - 0.5f), y1 = (int)ceilf(fmaxf(y[0], fmaxf(y[1], y[2])) + 0.5f);
            if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > W) x1 = W; if (y1 > H) y1 = H;
            for (int yy = y0; yy < y1; yy++) for (int xx = x0; xx < x1; xx++) {
                float px = xx + 0.5f, py = yy + 0.5f;
                float l0 = ((y[1] - y[2]) * (px - x[2]) + (x[2] - x[1]) * (py - y[2])) / det, l1 = ((y[2] - y[0]) * (px - x[2]) + (x[0] - x[2]) * (py - y[2])) / det, l2 = 1 - l0 - l1;
                int in = l0 >= 0 && l1 >= 0 && l2 >= 0;
                if (!in) { l0 = l0 < 0 ? 0 : l0; l1 = l1 < 0 ? 0 : l1; l2 = l2 < 0 ? 0 : l2; float s = l0 + l1 + l2; if (s < 1e-6f) continue; l0 /= s; l1 /= s; l2 /= s; }
                float qx = l0 * x[0] + l1 * x[1] + l2 * x[2], qy = l0 * y[0] + l1 * y[1] + l2 * y[2];
                float d = in ? 0 : sqrtf((qx - px) * (qx - px) + (qy - py) * (qy - py)); if (d > 0.8f) continue;
                T *c = &g[(size_t)yy * W + xx]; int s = sid[t];
                float q[3], n[3]; for (int j = 0; j < 3; j++) { q[j] = l0 * Tr->p[0][j] + l1 * Tr->p[1][j] + l2 * Tr->p[2][j]; n[j] = l0 * Tr->n[0][j] + l1 * Tr->n[1][j] + l2 * Tr->n[2][j]; }
                int found = -1; for (int i = 0; i < c->ns; i++) if (c->surf[i] == s) found = i;
                if (found < 0 && c->ns < K) { found = c->ns++; c->surf[found] = s; memcpy(c->pos[found], q, 12); memcpy(c->nrm[found], n, 12); }
                if (d < c->best) { c->best = d; c->bsurf = s; }
                if (in) c->inside = 1;
            }
        }
        long cov = 0, ins = 0, ext = 0, multi = 0, multifar = 0, extmulti = 0, extmultifar = 0, flip = 0; 
        for (size_t i = 0; i < (size_t)W * H; i++) {
            T *c = &g[i]; if (c->best > 1e8f) continue; cov++; if (c->inside) ins++; else ext++;
            if (c->ns > 1) {
                multi++; if (!c->inside) extmulti++;
                float mx = 0, nd = 1; for (int a = 0; a < c->ns; a++) for (int b = a + 1; b < c->ns; b++) {
                    float dx = c->pos[a][0] - c->pos[b][0], dy = c->pos[a][1] - c->pos[b][1], dz = c->pos[a][2] - c->pos[b][2]; float dd = sqrtf(dx * dx + dy * dy + dz * dz); if (dd > mx) mx = dd;
                    float dn = c->nrm[a][0] * c->nrm[b][0] + c->nrm[a][1] * c->nrm[b][1] + c->nrm[a][2] * c->nrm[b][2]; if (dn < nd) nd = dn; }
                if (mx > 200) { multifar++; if (!c->inside) extmultifar++; } if (nd < 0) flip++;
            }
        }
        printf("page %d (%dx%d): covered %ld (%.1f%%): centre inside a triangle %ld (%.1f%% of page), only within 0.8 texel %ld (%.1f%% of page)\n", k, W, H, cov, 100.0 * cov / ((double)W * H), ins, 100.0 * ins / ((double)W * H), ext, 100.0 * ext / ((double)W * H));
        printf("   texels touched by >=2 different surfaces: %ld (%.1f%% of covered); of those world positions >200 units apart: %ld; opposed normals (dot<0): %ld\n", multi, 100.0 * multi / cov, multifar, flip);
        printf("   extension-only texels with >=2 surfaces: %ld, of which >200 units apart: %ld (%.1f%% of extension texels)\n", extmulti, extmultifar, ext ? 100.0 * extmultifar / ext : 0.0);
        free(g);
    }
    return 0;
}

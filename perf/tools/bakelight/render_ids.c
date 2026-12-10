/* render_ids.c - id-buffer renderer for the HD-light calibration (perf/BAKED_LIGHT.md).
 * Draws the map's world surfaces (scene.bin of perf/tools/vct/prep_scene.py) from a camera and writes, per pixel:
 *   lightmap page (int16, -1 none), primary light index (int16), lightmap uv (2 x float), world position and vertex normal (3 x float each).
 * No textures, no static models (props, furniture): those pixels are wrong and the fit rejects them.
 * Camera: origin, yaw (degrees, Quake convention: yaw 0 looks along +x, +y is left), pitch 0, horizontal field of view.
 * Usage: render_ids scene.bin out.bin W H hfov_deg   < cameras on stdin: "x y z yaw" per line
 * Output: for every camera: W*H records of { int16 page, int16 light, float u, v, x, y, z, nx, ny, nz } (36 bytes). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
typedef struct { float p[3][3], uv[3][2], n[3][3]; int16_t page, light; } Tri;
typedef struct { int32_t type; float col[3], dir[3], org[3], radius, cosout, cosin; } Light;
typedef struct { int16_t page, light; float u, v, x, y, z, nx, ny, nz; } Px;

static int W, H;
static float *zb; static Px *img;

static void raster_tri(const float *s0, const float *s1, const float *s2, const float *w, const Tri *T, const float *wp) {
    /* s: screen x,y; w: view depth of the 3 vertices (>0); wp: world position of the vertices (9) */
    float minx = fminf(s0[0], fminf(s1[0], s2[0])), maxx = fmaxf(s0[0], fmaxf(s1[0], s2[0]));
    float miny = fminf(s0[1], fminf(s1[1], s2[1])), maxy = fmaxf(s0[1], fmaxf(s1[1], s2[1]));
    int x0 = (int)floorf(minx), x1 = (int)ceilf(maxx), y0 = (int)floorf(miny), y1 = (int)ceilf(maxy);
    if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 > W) x1 = W; if (y1 > H) y1 = H;
    float det = (s1[1] - s2[1]) * (s0[0] - s2[0]) + (s2[0] - s1[0]) * (s0[1] - s2[1]);
    if (fabsf(det) < 1e-9f) return;
    float iw[3] = {1 / w[0], 1 / w[1], 1 / w[2]};
    for (int y = y0; y < y1; y++) for (int x = x0; x < x1; x++) {
        float px = x + 0.5f, py = y + 0.5f;
        float l0 = ((s1[1] - s2[1]) * (px - s2[0]) + (s2[0] - s1[0]) * (py - s2[1])) / det;
        float l1 = ((s2[1] - s0[1]) * (px - s2[0]) + (s0[0] - s2[0]) * (py - s2[1])) / det;
        float l2 = 1 - l0 - l1;
        if (l0 < 0 || l1 < 0 || l2 < 0) continue;
        float q = l0 * iw[0] + l1 * iw[1] + l2 * iw[2];      /* 1/depth */
        float depth = 1 / q;
        size_t o = (size_t)y * W + x;
        if (depth >= zb[o]) continue;
        zb[o] = depth;
        float a = l0 * iw[0] / q, b = l1 * iw[1] / q, c = l2 * iw[2] / q;   /* perspective-correct weights */
        Px *P = &img[o];
        P->page = T->page; P->light = T->light;
        P->u = a * T->uv[0][0] + b * T->uv[1][0] + c * T->uv[2][0];
        P->v = a * T->uv[0][1] + b * T->uv[1][1] + c * T->uv[2][1];
        P->x = a * wp[0] + b * wp[3] + c * wp[6]; P->y = a * wp[1] + b * wp[4] + c * wp[7]; P->z = a * wp[2] + b * wp[5] + c * wp[8];
        P->nx = a * T->n[0][0] + b * T->n[1][0] + c * T->n[2][0]; P->ny = a * T->n[0][1] + b * T->n[1][1] + c * T->n[2][1]; P->nz = a * T->n[0][2] + b * T->n[1][2] + c * T->n[2][2];
    }
}

int main(int argc, char **argv) {
    if (argc < 6) { fprintf(stderr, "usage: render_ids scene.bin out.bin W H hfov < cameras\n"); return 1; }
    FILE *f = fopen(argv[1], "rb"); if (!f) return 1;
    char magic[4]; float bb[6]; int ntri, nlight, dims[4];
    if (fread(magic, 1, 4, f) != 4 || fread(bb, 4, 6, f) != 6 || fread(&ntri, 4, 1, f) != 1 || fread(&nlight, 4, 1, f) != 1 || fread(dims, 4, 4, f) != 4) return 1;
    for (int k = 0; k < 2; k++) {                       /* skip the two mask pages */
        int mw, mh; if (fread(&mw, 4, 1, f) != 1 || fread(&mh, 4, 1, f) != 1) return 1; fseek(f, (long)mw * mh, SEEK_CUR);
    }
    fseek(f, sizeof(Light) * nlight, SEEK_CUR);
    Tri *tris = malloc(sizeof(Tri) * ntri); if (fread(tris, sizeof(Tri), ntri, f) != (size_t)ntri) return 1; fclose(f);
    W = atoi(argv[3]); H = atoi(argv[4]); float hfov = (float)atof(argv[5]);
    float tanh_ = tanf(hfov * 3.14159265f / 360.0f), tanv = tanh_ * H / W;
    zb = malloc(sizeof(float) * W * H); img = malloc(sizeof(Px) * W * H);
    FILE *o = fopen(argv[2], "wb");
    float cx, cy, cz, yaw; int nc = 0;
    while (scanf("%f %f %f %f", &cx, &cy, &cz, &yaw) == 4) {
        for (int i = 0; i < W * H; i++) { zb[i] = 1e30f; img[i].page = -1; img[i].light = 0; img[i].u = img[i].v = img[i].x = img[i].y = img[i].z = img[i].nx = img[i].ny = img[i].nz = 0; }
        float yr = yaw * 3.14159265f / 180, fx = cosf(yr), fy = sinf(yr), lx = -sinf(yr), ly = cosf(yr);
        for (int t = 0; t < ntri; t++) {
            Tri *T = &tris[t]; if (T->page < 0) continue;
            float vx[3], vy[3], vd[3], vu[3];           /* view space: right, up, depth */
            for (int i = 0; i < 3; i++) {
                float rx = T->p[i][0] - cx, ry = T->p[i][1] - cy, rz = T->p[i][2] - cz;
                vd[i] = rx * fx + ry * fy; vx[i] = -(rx * lx + ry * ly); vu[i] = rz;
            }
            /* clip against the near plane (depth 4): polygon of up to 4 vertices */
            float nearz = 4.0f; float px_[4], py_[4], pd_[4], pw[4][3]; int n = 0;
            for (int i = 0; i < 3; i++) {
                int j = (i + 1) % 3; int in_i = vd[i] >= nearz, in_j = vd[j] >= nearz;
                if (in_i) { px_[n] = vx[i]; py_[n] = vu[i]; pd_[n] = vd[i]; memcpy(pw[n], T->p[i], 12); n++; }
                if (in_i != in_j) {
                    float s = (nearz - vd[i]) / (vd[j] - vd[i]);
                    px_[n] = vx[i] + s * (vx[j] - vx[i]); py_[n] = vu[i] + s * (vu[j] - vu[i]); pd_[n] = nearz;
                    for (int c = 0; c < 3; c++) pw[n][c] = T->p[i][c] + s * (T->p[j][c] - T->p[i][c]);
                    n++;
                }
            }
            if (n < 3) continue;
            /* the clipped polygon's uv: recompute by barycentric of the original triangle (world positions) is complex; use
               the original uv only when nothing was clipped, otherwise interpolate along the edges (same s) */
            float suv[4][2]; int m = 0;
            for (int i = 0; i < 3; i++) {
                int j = (i + 1) % 3; int in_i = vd[i] >= nearz, in_j = vd[j] >= nearz;
                if (in_i) { suv[m][0] = T->uv[i][0]; suv[m][1] = T->uv[i][1]; m++; }
                if (in_i != in_j) { float s = (nearz - vd[i]) / (vd[j] - vd[i]); suv[m][0] = T->uv[i][0] + s * (T->uv[j][0] - T->uv[i][0]); suv[m][1] = T->uv[i][1] + s * (T->uv[j][1] - T->uv[i][1]); m++; }
            }
            for (int k = 1; k + 1 < n; k++) {
                int id[3] = {0, k, k + 1}; float s[3][2], d[3], wp[9]; Tri T2 = *T;
                for (int i = 0; i < 3; i++) {
                    s[i][0] = (px_[id[i]] / (pd_[id[i]] * tanh_) * 0.5f + 0.5f) * W;
                    s[i][1] = (0.5f - py_[id[i]] / (pd_[id[i]] * tanv) * 0.5f) * H;
                    d[i] = pd_[id[i]]; memcpy(&wp[i * 3], pw[id[i]], 12);
                    T2.uv[i][0] = suv[id[i]][0]; T2.uv[i][1] = suv[id[i]][1];
                }
                raster_tri(s[0], s[1], s[2], d, &T2, wp);
            }
        }
        fwrite(img, sizeof(Px), (size_t)W * H, o); nc++;
    }
    fclose(o); fprintf(stderr, "%d cameras written\n", nc);
    return 0;
}

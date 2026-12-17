/* T4: synthetic scenes against the UNMODIFIED baker (vct_bake.c is #included, its main renamed).
 * Scenes: thin wall front/back, red + green walls, 45-degree wall, wall seen face-on vs edge-on (directional opacity).
 * Prints, per cone distance, the radiance and opacity the unmodified cone march returns. Build: gcc -O2 -o t4 t4_mips.c -lm */
#define main vct_main
#include "../vct_bake.c"
#undef main

static void quad(Tri *t, float *a, float *b, float *c, float *d, float *n, float u0, float u1) {
    float *v[4] = {a, b, c, d}; int idx[6] = {0, 1, 2, 0, 2, 3};
    for (int k = 0; k < 2; k++) for (int i = 0; i < 3; i++) {
        memcpy(t[k].p[i], v[idx[k * 3 + i]], 12); memcpy(t[k].n[i], n, 12);
        t[k].uv[i][0] = u0 + (u1 - u0) * 0.5f; t[k].uv[i][1] = 0.5f; t[k].page = 0; t[k].light = 0; }
}
static void scene_begin(int ntr) {
    bb[0] = bb[1] = bb[2] = -400; bb[3] = bb[4] = bb[5] = 400; vox = 20; nlv = 0; npg = 1; ntri = ntr; nlight = 0;
    pg[0].w = pg[0].h = 8; pg[0].D = calloc(8 * 8 * 3, 4); tris = calloc(ntr, sizeof(Tri));
}
static void report(const char *name, float *o, float *d, float tanh_) {
    printf("%-34s", name);
    for (float md = 100; md <= 600; md += 100) { float r[3]; float a = cone(o, d, tanh_, md, r); printf("  d<=%3.0f: rgb(%.2f %.2f %.2f) a=%.2f", md, r[0], r[1], r[2], a); }
    printf("\n");
}
static void unit(float *v) { float l = sqrtf(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]); for (int i = 0; i < 3; i++) v[i] /= l; }
int main(void) {
    if (getenv("VCT_DIROPAC")) F_DIR = atoi(getenv("VCT_DIROPAC"));
    if (getenv("VCT_INJFRONT")) F_INJ = atoi(getenv("VCT_INJFRONT"));
    const float TH = 0.577f;
    /* A: thin wall x=0, emits toward +x (red 10). */
    scene_begin(2);
    { float a[3] = {0, -300, -300}, b[3] = {0, 300, -300}, c[3] = {0, 300, 300}, d[3] = {0, -300, 300}, n[3] = {1, 0, 0}; quad(tris, a, b, c, d, n, 0, 1); }
    for (int i = 0; i < 64; i++) { pg[0].D[i * 3] = 10; pg[0].D[i * 3 + 1] = 0; pg[0].D[i * 3 + 2] = 0; }
    voxelise(1.0f);
    printf("== A thin wall (x=0, 0 thick, emits toward +x, albedo 1, D=10 red). Expected: front sees ~red, back sees 0\n");
    { float o[3] = {40, 0, 0}, d[3] = {-1, 0, 0}; report("front probe x=+40, cone -x", o, d, TH); }
    { float o[3] = {-40, 0, 0}, d[3] = {1, 0, 0}; report("BACK probe x=-40, cone +x", o, d, TH); }
    { float o[3] = {-40, 0, 0}, d[3] = {1, 0, 0}; report("BACK probe, narrow cone (0.1)", o, d, 0.1f); }
    printf("== A2 wall voxel read at every mip level (point on the wall, face +x faces looking back)\n");
    for (int l = 0; l < nlv; l++) { float q[3] = {10, 0, 0}, dd[3] = {-1, 0, 0}, a, r[3]; sample_level(l, q, dd, &a, r); printf("level %d (cell %4.0f): alpha %.3f  premultiplied red %.3f\n", l, vox * (1 << l), a, r[0]); }
    { float q[3] = {-10, 0, 0}, dd[3] = {1, 0, 0}, a, r[3]; sample_level(0, q, dd, &a, r); printf("level 0 at x=-10 (empty side voxel): alpha %.3f red %.3f\n", a, r[0]); }
    /* D: face-on vs edge-on directional opacity, same scene */
    printf("== D directional opacity (same wall). Face-on cone along x vs edge-on cone along y at x offset 0, 10, 30\n");
    { float o[3] = {-60, 0, 0}, d[3] = {1, 0, 0}; report("face-on (through the wall)", o, d, 0.1f); }
    float offs[3] = {0, 10, 30};
    for (int k = 0; k < 3; k++) { float o[3] = {offs[k], -380, 0}, d[3] = {0, 1, 0}; char nm[64]; sprintf(nm, "edge-on along y, x offset %.0f", offs[k]); report(nm, o, d, 0.1f); }
    /* B: red wall x=+200 (normal -x), green wall x=-200 (normal +x) */
    scene_begin(4);
    { float a[3] = {200, -300, -300}, b[3] = {200, 300, -300}, c[3] = {200, 300, 300}, d[3] = {200, -300, 300}, n[3] = {-1, 0, 0}; quad(tris, a, b, c, d, n, 0.1f, 0.2f); }
    { float a[3] = {-200, -300, -300}, b[3] = {-200, 300, -300}, c[3] = {-200, 300, 300}, d[3] = {-200, -300, 300}, n[3] = {1, 0, 0}; quad(tris + 2, a, b, c, d, n, 0.6f, 0.7f); }
    for (int i = 0; i < 64; i++) { int col = i % 8; float *D = &pg[0].D[i * 3]; if (col < 4) { D[0] = 10; D[1] = 0; D[2] = 0; } else { D[0] = 0; D[1] = 10; D[2] = 0; } }
    voxelise(1.0f);
    printf("== B red wall (x=+200 faces -x) and green wall (x=-200 faces +x). Expected: +x cone pure red, -x cone pure green\n");
    { float o[3] = {0, 0, 0}, d[3] = {1, 0, 0}; report("cone +x wide (0.577)", o, d, TH); }
    { float o[3] = {0, 0, 0}, d[3] = {-1, 0, 0}; report("cone -x wide (0.577)", o, d, TH); }
    { float o[3] = {0, 0, 0}, d[3] = {0, 1, 0}; report("cone +y (sees only the wall edges)", o, d, TH); }
    { float o[3] = {0, 0, 0}, d[3] = {0.7071f, 0.7071f, 0}; report("cone diagonal +x+y wide", o, d, TH); }
    /* C: 45 degree wall through the origin, normal (1,1,0)/sqrt2, emits toward +n */
    scene_begin(2);
    { float n[3] = {0.7071f, 0.7071f, 0}; float a[3] = {-250, 250, -300}, b[3] = {250, -250, -300}, c[3] = {250, -250, 300}, d[3] = {-250, 250, 300}; quad(tris, a, b, c, d, n, 0, 1); }
    for (int i = 0; i < 64; i++) { pg[0].D[i * 3] = 10; }
    voxelise(1.0f);
    printf("== C 45-degree wall (D=10, albedo 1). Cone along -normal from distance 60 vs the axis-aligned wall in A: ideal reading identical\n");
    { float n[3] = {0.7071f, 0.7071f, 0}, o[3] = {42.4f, 42.4f, 0}, d[3] = {-0.7071f, -0.7071f, 0}; report("front probe, cone -n", o, d, TH); }
    { float o[3] = {-42.4f, -42.4f, 0}, d[3] = {0.7071f, 0.7071f, 0}; report("BACK probe, cone +n", o, d, TH); }
    return 0;
}

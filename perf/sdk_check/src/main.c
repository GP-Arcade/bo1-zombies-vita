/* Smallest useful vitaGL app: fixed-function coloured triangle, D-pad/START input, frame-time readout in the title bar-less overlay is left to you.
 * Pattern used by Frostfall Blocks: game logic elsewhere, GL calls in one place, one vglSwapBuffers per frame. */
#include <vitaGL.h>
#include <psp2/ctrl.h>
#include <psp2/kernel/processmgr.h>
#include <math.h>
/* vitashark (linked by vitaGL) imports two SceShaccCgExt calls that only the runtime shader compiler uses.  A fixed-function app never calls them;
 * defining them here avoids having to link the taiHEN-based extension library.  (If you do use shaders, link libSceShaccCgExt instead.) */
int sceShaccCgExtEnableExtensions(void) { return 0; }
void sceShaccCgExtDisableExtensions(void) {}

int main(void) {
    vglInit(0x800000);                                   /* extra GPU pool bytes for vitaGL */
    sceCtrlSetSamplingMode(SCE_CTRL_MODE_ANALOG);
    glViewport(0, 0, 960, 544);
    float t = 0; int run = 1;
    while (run) {
        SceCtrlData pad; sceCtrlPeekBufferPositive(0, &pad, 1);
        if (pad.buttons & SCE_CTRL_START) run = 0;
        t += (pad.buttons & SCE_CTRL_CROSS) ? 0.08f : 0.02f;
        glClearColor(0.05f, 0.08f, 0.15f, 1); glClear(GL_COLOR_BUFFER_BIT);
        glMatrixMode(GL_PROJECTION); glLoadIdentity(); glOrthof(0, 960, 544, 0, -1, 1);
        glMatrixMode(GL_MODELVIEW); glLoadIdentity();
        glTranslatef(480, 272, 0); glRotatef(t * 57.3f, 0, 0, 1);
        const float v[] = {0, -120, 104, 60, -104, 60};
        const float c[] = {1, .3f, .2f, 1,  .2f, 1, .3f, 1,  .3f, .4f, 1, 1};
        glEnableClientState(GL_VERTEX_ARRAY); glEnableClientState(GL_COLOR_ARRAY);
        glVertexPointer(2, GL_FLOAT, 0, v); glColorPointer(4, GL_FLOAT, 0, c);
        glDrawArrays(GL_TRIANGLES, 0, 3);
        vglSwapBuffers(GL_FALSE);
    }
    sceKernelExitProcess(0);
    return 0;
}

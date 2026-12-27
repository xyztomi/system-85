/* Controlled LCD swaps with no firmware, hardware access or real sleeps required. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "disp.h"
#include "hud.h"

enum { SURFACE = 0x03dc2fa8, EGL = 42, PRESENT = 0x972532,
       FRONT = 0x0564cd00, BACK = 0x059d0d00, STRIDE = 5120 };
static u32 now, index_lcd = 1, next_index = 2, visible;
static int before_timeout, interrupt_begin, start_swap, finish_after, waits, clears, cleans, losses, copies;

void host_before_timeout(void)
{
    if (before_timeout) {
        assert(disp_swap_pre(EGL, &next_index, PRESENT));
        disp_swap_post(EGL, &next_index, PRESENT);
        assert(disp_state() == DISP_STOCK && visible == 3);
    }
}

u32 p_ticks(void)
{
    /* A frame-begin swap can keep the GUI busy but return without a post hook. */
    if (interrupt_begin) {
        interrupt_begin = 0;
        disp_poll(now);
        assert(waits == 300 && !clears && !cleans && losses == 1);
    }
    return now;
}
u32 p_peek32(u32 addr)
{
    switch (addr) {
    case 0x03dc3058 + 0x2c: return SURFACE;
    case 0x03dc3090 + 0x2c: return 0;
    case 0x03c0543c: return ~0u;
    case SURFACE + 4: return EGL;
    case SURFACE + 0x10: return FRONT;
    case SURFACE + 0x14: return BACK;
    case 0x01d93640: /* Present interrupts the timeout poll during its scan-out check. */
        if (start_swap) {
            start_swap = 0;
            assert(disp_swap_pre(EGL, &next_index, PRESENT));
        }
        return index_lcd == 1 ? FRONT : BACK;
    default: assert(0); return 0;
    }
}
u16 p_peek16(u32 addr) { assert(addr == SURFACE + 14); return index_lcd; }
void p_poke16(u32 addr, u16 value) { assert(addr == SURFACE + 14); index_lcd = value; }
int dly_tsk(u32 ticks)
{
    assert(ticks == 1 && waits < 300);
    now++;
    if (++waits == finish_after) disp_swap_post(EGL, &next_index, PRESENT);
    return 0;
}

void vis_reapply(int out)
{
    u32 mask[11] = {out, 1, 0, 0, 1, 1, 1, 1};
    disp_vis_hook(mask);
}
u32 host_apply(u32 *v) { visible = v[4] + v[5] + v[6]; return 0; }
void buf_copy(u32 dst, u32 src) { assert(dst == FRONT && src == BACK); copies++; }
void hud_swap_begin(u32 back) { assert(back == BACK); }
void hud_swap_end(u32 front) { assert(front == BACK); }
void hud_buffer_copied(u32 dst, u32 src) { assert(dst == FRONT && src == BACK); }
void hud_buffer_lost(u32 fb) { assert(fb == FRONT || fb == BACK); losses++; }
void *p_memset(void *dst, int c, u32 len)
{
    assert((uintptr_t)dst == FRONT + clears * STRIDE && !c && len == 2880);
    clears++;
    return dst;
}
void dcache_clean(void *dst, u32 len)
{
    assert((uintptr_t)dst == FRONT + cleans * STRIDE && len == 2880);
    cleans++;
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    int suppressed = !strcmp(argv[1], "suppressed");
    int timeout = suppressed || !strcmp(argv[1], "timeout");
    int busy = !strcmp(argv[1], "busy");
    before_timeout = !strcmp(argv[1], "before-timeout");
    assert(before_timeout || timeout || busy || !strcmp(argv[1], "gui-first"));
    assert(disp_install());
    disp_sync_on = disp_release_wait_ms = 0;
    assert(disp_own() && disp_front() == FRONT && !visible);
    disp_release(DISP_REL_CLOSE, 0);
    now += 1500;
    start_swap = !timeout && !before_timeout;
    finish_after = busy || suppressed ? 0 : 1;
    if (suppressed) {
        interrupt_begin = 1;
        assert(!disp_swap_pre(EGL, &next_index, 0x9721dc));
    }
    disp_poll(now);
    if (busy) {
        assert(waits == 300 && !copies && !clears && !cleans && losses == 1);
        assert(disp_state() == DISP_RELEASING && !disp_get_stats()->releases);
        disp_swap_post(EGL, &next_index, PRESENT);
        disp_poll(now);
    }
    if (timeout) {
        assert(waits == (suppressed ? 300 : 0) && !copies && clears == 480 && cleans == 480 && losses == 2);
    } else {
        assert(waits == (busy ? 300 : before_timeout ? 0 : 1));
        assert(copies == 1 && !clears && !cleans && losses == 1);
    }
    assert(disp_state() == DISP_STOCK && visible == 3);
    const disp_stats *stats = disp_get_stats();
    assert(!stats->rel_req && stats->releases == 1 && stats->release_timeouts == timeout);
    assert(disp_own() && disp_front() == (timeout ? FRONT : BACK) && !visible);
    printf("%s handoff passed\n", argv[1]);
}

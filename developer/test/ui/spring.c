#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "ui.h"

static int trace;

/* List and sheet use 3 Hz, the row highlight uses 3.6 Hz. */
static int check(int from, int to, int hz100, int zeta100, int reverse)
{
    if (trace) printf("%d %d %d %d %d\n", from, to, hz100, zeta100, reverse);
    spring s = { Q16(from), 0 };
    int low = from < to ? from : to, high = from > to ? from : to;
    int distance = high - low, target = Q16(to);
    int margin = distance <= 86 ? Q16(distance) / 50 : Q16(60);
    for (int ms = 0; ms < 3000; ms += 16) {
        if (reverse && ms == 64) {
            if (s.x == Q16(from) || s.x == target || !s.v) break;
            target = Q16(from);
        }
        int previous = s.x;
        int moving = spring_step(&s, target, ms + 16 > 3000 ? 3000 - ms : 16, hz100, zeta100);
        if (trace) printf("%d %d %d\n", moving, s.x, s.v);
        if (s.x < Q16(low) - margin || s.x > Q16(high) + margin) break;
        /* One menu row or the normalized sheet should glide, never snap. */
        if (distance <= 86 && abs(s.x - previous) > Q16(distance) / 4) break;
        if (!moving) {
            if ((!reverse || ms >= 64) && s.x == target && !s.v) return 0;
            break;
        }
    }
    fprintf(stderr, "FAIL %d -> %d%s (%d/100 Hz), position %.3f\n",
            from, to, reverse ? " and back" : "", hz100, s.x / 65536.0);
    return 1;
}

int main(int argc, char **argv)
{
    trace = argc == 2 && !strcmp(argv[1], "--trace");
    const int distances[] = { 86, 300, 2049, 28000, 32000 };
    int failures = 0;
    for (unsigned i = 0; i < sizeof distances / sizeof distances[0]; i++) {
        int d = distances[i];
        for (int reverse = 0; reverse <= (d == 28000); reverse++) {
            failures += check(0, d, 300, 95, reverse);
            failures += check(d, 0, 300, 95, reverse);
            failures += check(0, d, 360, 82, reverse);
            failures += check(d, 0, 360, 82, reverse);
        }
    }
    failures += check(0, 1, 300, 95, 0);
    failures += check(1, 0, 300, 95, 0);
    if (!failures && !trace) puts("spring: jumps, reversals, menu rows and sheets settled");
    return failures != 0;
}

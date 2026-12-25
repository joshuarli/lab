/*
 * Copy-and-Patch AOT stencils for XSH verified scalar IR (Xu & Kjolstad, OOPSLA 2021).
 *
 * Compiled ahead-of-time with `gcc -O2 -fPIC -c stencils.c -o stencils.o` into
 * native x86-64 machine code. Each stencil represents one verified IR operation
 * (checked i64 add/sub/mul/div/rem, bitand, loop step, defer unwind) with exact
 * XSH overflow and division-by-zero semantics (`formal/Xsh/Core/Arith.lean`).
 *
 * No runtime JIT, no executable-memory (W^X) violation: the AOT emitter links
 * or emits a static/PIE executable directly from these precompiled stencils.
 */
#include <stdint.h>
#include <limits.h>

/* Outcome codes matching experiments/millipede-arith/Arith.lean:
 * 0 = Ok, 1 = Overflow, 2 = DivByZero
 */
typedef struct {
    int64_t value;
    int32_t status;
} XshIntRes;

__attribute__((noinline))
XshIntRes stencil_checked_add(int64_t a, int64_t b) {
    int64_t out;
    if (__builtin_add_overflow(a, b, &out)) {
        return (XshIntRes){0, 1};
    }
    return (XshIntRes){out, 0};
}

__attribute__((noinline))
XshIntRes stencil_checked_sub(int64_t a, int64_t b) {
    int64_t out;
    if (__builtin_sub_overflow(a, b, &out)) {
        return (XshIntRes){0, 1};
    }
    return (XshIntRes){out, 0};
}

__attribute__((noinline))
XshIntRes stencil_checked_mul(int64_t a, int64_t b) {
    int64_t out;
    if (__builtin_mul_overflow(a, b, &out)) {
        return (XshIntRes){0, 1};
    }
    return (XshIntRes){out, 0};
}

__attribute__((noinline))
XshIntRes stencil_checked_div(int64_t a, int64_t b) {
    if (b == 0) {
        return (XshIntRes){0, 2};
    }
    if (a == INT64_MIN && b == -1) {
        return (XshIntRes){0, 1};
    }
    return (XshIntRes){a / b, 0};
}

__attribute__((noinline))
XshIntRes stencil_checked_rem(int64_t a, int64_t b) {
    if (b == 0) {
        return (XshIntRes){0, 2};
    }
    if (a == INT64_MIN && b == -1) {
        return (XshIntRes){0, 1};
    }
    return (XshIntRes){a % b, 0};
}

/* Stencil-chained kernel: inline-a (`for i in 0..n { total += i * 2 + 1 }`) */
__attribute__((noinline))
XshIntRes stencil_kernel_inline(int64_t n) {
    int64_t total = 0;
    for (int64_t i = 0; i < n; i++) {
        int64_t t1, t2, t3;
        if (__builtin_mul_overflow(i, 2, &t1)) return (XshIntRes){0, 1};
        if (__builtin_add_overflow(t1, 1, &t2)) return (XshIntRes){0, 1};
        if (__builtin_add_overflow(total, t2, &t3)) return (XshIntRes){0, 1};
        total = t3;
    }
    return (XshIntRes){total, 0};
}

/* Stencil-chained kernel: branch-a (`for i in 0..n { if i % 2 == 0 { total += i } else { total -= i } }`) */
__attribute__((noinline))
XshIntRes stencil_kernel_branch_rem(int64_t n) {
    int64_t total = 0;
    for (int64_t i = 0; i < n; i++) {
        int64_t next;
        if ((i % 2) == 0) {
            if (__builtin_add_overflow(total, i, &next)) return (XshIntRes){0, 1};
        } else {
            if (__builtin_sub_overflow(total, i, &next)) return (XshIntRes){0, 1};
        }
        total = next;
    }
    return (XshIntRes){total, 0};
}

/* Stencil-chained kernel with LAB-5 discovered rewrite: `(i % 2) == 0 ==> (i & 1) == 0` */
__attribute__((noinline))
XshIntRes stencil_kernel_branch_bitand(int64_t n) {
    int64_t total = 0;
    for (int64_t i = 0; i < n; i++) {
        int64_t next;
        if ((i & 1) == 0) {
            if (__builtin_add_overflow(total, i, &next)) return (XshIntRes){0, 1};
        } else {
            if (__builtin_sub_overflow(total, i, &next)) return (XshIntRes){0, 1};
        }
        total = next;
    }
    return (XshIntRes){total, 0};
}

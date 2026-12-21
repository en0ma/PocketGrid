/* Verifier-1 owned fixture: guest-to-guest internal calls (bl/ret round-trips).
 * Target: arm64-apple-ios17.0, -O0 and -O1. Exercises internal branch-link to
 * local symbols, link register save/restore, returns, recursion and (at -O1)
 * tail-call branches.
 */
__attribute__((noinline)) static int helper_add(int a, int b) { return a + b; }

__attribute__((noinline)) static int helper_double(int x) { return helper_add(x, x); }

int call_roundtrip(int a, int b) {
    int r = helper_add(a, b);
    r = helper_double(r);
    r = helper_add(r, a);
    return r;
}

__attribute__((noinline)) static long fact(long n) {
    if (n <= 1) {
        return 1;
    }
    return n * fact(n - 1);
}

long call_recursive(long n) { return fact(n); }

__attribute__((noinline)) static int tail_helper(int a, int b) { return a - b; }

int call_tail(int a, int b) { return tail_helper(a, b); }

int entry(int a, int b) {
    int s = call_roundtrip(a, b);
    s = s + (int)call_recursive(5);
    s = s + call_tail(a, b);
    return s;
}

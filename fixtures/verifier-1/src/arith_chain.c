/* Verifier-1 owned fixture: compiler-generated arithmetic (add/sub chains).
 * Target: arm64-apple-ios17.0, -O0 and -O1. Encodings exercised: ADD/SUB
 * register, immediate, shifted forms in 32- and 64-bit widths.
 */
int arith32_chain(int a, int b, int c) {
    int r = a + b;
    r = r + c;
    r = r - a;
    r = r - b;
    r = r + 7;
    r = r - 3;
    return r;
}

long arith64_chain(long a, long b, long c) {
    long r = a + b;
    r = r + c;
    r = r - a;
    r = r + 1000;
    r = r - 5000;
    return r;
}

int arith_shifted(int a, int b, int c) {
    int t = (b << 2) + (c >> 1);
    t = t - (b * 8);
    t = t + (c * 16);
    return a + t;
}

int arith_imm_forms(int a) {
    int r = a + 1;
    r = r + 4095;
    r = r - 4096;
    r = r + 12;
    r = r - 0xfff;
    return r;
}

int entry(int a, int b) {
    int s = arith32_chain(a, b, 3);
    s = s + (int)arith64_chain((long)a, (long)b, 3);
    s = s + arith_shifted(a, b, 3);
    s = s + arith_imm_forms(a);
    return s;
}

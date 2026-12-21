__attribute__((noinline)) long helper(long a) { return a + 7; }
long entry(long a) { long r = helper(a); return r * 2; }

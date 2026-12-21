/* research-1 owned fixture: A64 stack encodings (SP adjust, STP/LDP pairs). */
extern int g(int, int);
int frame_off(int a, int b) { return g(a, b); }
int leaf_local(void) { int x[8]; x[0] = 1; return x[0]; }
int heavy(int a, int b, int c, int d) {
  int s = 0;
  s += g(a, a); s += g(b, b); s += g(c, c); s += g(d, d);
  return s;
}
int sp_imm_big(int a) { volatile int t[1024]; t[a] = 1; return t[a]; }

/* research-1 owned fixture: A64 call encodings (BL/BLR/RET family). */
extern int direct(int);
typedef int (*fp)(int, int);
int call_direct(int a) { return direct(a); }
int call_indirect(fp f, int a, int b) { return f(a, b); }
int call_tail(int a) { return direct(a + 1); }
int ret_void(void) { return 73; }
int call_two(fp f, int a) { return f(a, a) + direct(a); }

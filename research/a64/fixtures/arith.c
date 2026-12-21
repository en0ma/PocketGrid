/* research-1 owned fixture: A64 arithmetic encodings (ADD/SUB family).
 * Each function is written so clang -target arm64-apple-ios17.0 emits the
 * encoding forms documented in research/a64/arithmetic.md.
 * Reproduce: see research/a64/README.md reproduce commands.
 */
int add_reg(int a, int b) { return a + b; }          /* ADD register, 32-bit */
long add_reg64(long a, long b) { return a + b; }     /* ADD register, 64-bit */
int add_imm(int a) { return a + 7; }                  /* ADD immediate */
long add_imm64(long a) { return a + 7; }             /* ADD immediate 64-bit */
int add_imm_shift(long a) { return (int)(a + 0x5000); } /* ADD imm <<12 */
long add_imm_shift64(long a) { return a + 0x123000; }   /* ADD imm <<12 64-bit */
int add_shifted(int a, int b) { return a + (b << 3); }  /* ADD shifted LSL */
int add_shifted_lsr(int a, unsigned b) { return a + (int)(b >> 2); }
int add_shifted_asr(int a, int b) { return a + (b >> 2); }
int sub_reg(int a, int b) { return a - b; }
long sub_reg64(long a, long b) { return a - b; }
int sub_imm(int a) { return a - 7; }
long sub_imm64(long a) { return a - 7; }
int sub_shifted(int a, int b) { return a - (b << 1); }
int adds_flags(int a, int b, int *r) { return __builtin_add_overflow(a, b, r); }
unsigned addu_flags(unsigned a, unsigned b, unsigned *r) { return __builtin_add_overflow(a, b, r); }
int subs_flags(int a, int b, int *r) { return __builtin_sub_overflow(a, b, r); }
unsigned subu_flags(unsigned a, unsigned b, unsigned *r) { return __builtin_sub_overflow(a, b, r); }
int cmp_eq(int a, int b) { return a == b; }
int cmp_imm(int a) { return a == 100; }
int cmn_imm(int a) { return a == -100; }

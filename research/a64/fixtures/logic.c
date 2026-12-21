/* research-1 owned fixture: A64 logical encodings (AND/ORR/EOR/ANDS family). */
int and_reg(int a, int b) { return a & b; }
long and_reg64(long a, long b) { return a & b; }
int orr_reg(int a, int b) { return a | b; }
long orr_reg64(long a, long b) { return a | b; }
int eor_reg(int a, int b) { return a ^ b; }
long eor_reg64(long a, long b) { return a ^ b; }
int and_imm(int a) { return a & 0xff0; }
long and_imm64(long a) { return a & 0xffffffff00000000UL; }
int orr_imm(int a) { return a | 0xff; }
long orr_imm64(long a) { return a | 0xffff; }
int eor_imm(int a) { return a ^ 0xff00; }
int and_shifted(int a, int b) { return a & (b << 3); }
int orr_shifted(int a, int b) { return a | (b >> 2); }
int eor_shifted(int a, int b) { return a ^ (b >> 1); }
int ands_flags(int a) { return (a & 4) ? 1 : 2; }
int ands_reg_flags(int a, int b) { return (a & b) == 0; }
int tst_imm(int a) { return (a & 0xf0f0) == 0; }

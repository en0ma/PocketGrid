/* engineer-1 owned fixture: A64 arithmetic/logical decode cross-check.
   Compiled: clang -target arm64-apple-ios17.0 -O1 -c src/arith_logic.c -o obj/arith_logic_O1.o
   Disassembled: llvm-objdump -d obj/arith_logic_O1.o > dis/arith_logic_O1.txt
   Encodings recorded in factory/test_arm64_decode.py come from this output only. */
volatile int g_w;
volatile long g_x;

int pick_int(int a, int b) { return (a ^ b) & 1 ? a : b; }
long pick_long(long a, long b) { return (a ^ b) & 1 ? a : b; }

int add_reg_w(int a, int b) { return pick_int(a, b) + pick_int(b, a); }
long add_reg_x(long a, long b) { return pick_long(a, b) + pick_long(b, a); }
int sub_reg_w(int a, int b) { return pick_int(a, b) - pick_int(b, a); }
long sub_reg_x(long a, long b) { return pick_long(a, b) - pick_long(b, a); }

int add_imm_w(int a) { return pick_int(a, 7) + 7; }
long add_imm_x(long a) { return pick_long(a, 7) + 0x5000; }
int sub_imm_w(int a) { return pick_int(a, 7) - 7; }
long sub_imm_x(long a) { return pick_long(a, 7) - 0x900; }

int add_lsl_w(int a, int b) { return pick_int(a, b) + (pick_int(b, a) << 3); }
long add_lsl_x(long a, long b) { return pick_long(a, b) + (pick_long(b, a) << 5); }
int add_lsr_w(int a, int b) { return pick_int(a, b) + ((unsigned)pick_int(b, a) >> 2); }
long add_lsr_x(long a, long b) { return pick_long(a, b) + ((unsigned long)pick_long(b, a) >> 4); }
int add_asr_w(int a, int b) { return pick_int(a, b) + (pick_int(b, a) >> 2); }
long add_asr_x(long a, long b) { return pick_long(a, b) + (pick_long(b, a) >> 6); }
int sub_lsl_w(int a, int b) { return pick_int(a, b) - (pick_int(b, a) << 1); }
long sub_lsr_x(long a, long b) { return pick_long(a, b) - ((unsigned long)pick_long(b, a) >> 3); }

int and_reg_w(int a, int b) { return pick_int(a, b) & pick_int(b, a); }
long and_reg_x(long a, long b) { return pick_long(a, b) & pick_long(b, a); }
int orr_reg_w(int a, int b) { return pick_int(a, b) | pick_int(b, a); }
long orr_reg_x(long a, long b) { return pick_long(a, b) | pick_long(b, a); }
int eor_reg_w(int a, int b) { return pick_int(a, b) ^ pick_int(b, a); }
long eor_reg_x(long a, long b) { return pick_long(a, b) ^ pick_long(b, a); }

int and_imm_w(int a) { return pick_int(a, 0xff0) & 0xff0; }
long and_imm_x(long a) { return pick_long(a, 0xffffffff00) & 0xffffffff00; }
int orr_imm_w(int a) { return pick_int(a, 0xff) | 0xff; }
long orr_imm_x(long a) { return pick_long(a, 0xffff) | 0xffff; }
int eor_imm_w(int a) { return pick_int(a, 0xff00) ^ 0xff00; }
long eor_imm_x(long a) { return pick_long(a, 0x8000000000000000) ^ 0x8000000000000000; }

int add_imm_w_shift(int a) { return pick_int(a, 0x5000) + 0x5000; }
long sub_imm_x_shift(long a) { return pick_long(a, 0x5000) - 0x5000; }
int sub_imm_w_shift(int a) { return pick_int(a, 0x9000) - 0x9000; }
long orr_lsr_x(long a, long b) { return pick_long(a, b) | ((unsigned long)pick_long(b, a) >> 2); }
int eor_ror_w(int a, int b) { return pick_int(a, b) ^ ((unsigned)pick_int(b, a) >> 31 | pick_int(b, a) << 1); }
void stack_adjust(void) { volatile long pad[4]; pad[0] = 1; pad[3] = pad[0] + 2; g_x = pad[3]; }
int and_lsl_w(int a, int b) { return pick_int(a, b) & (pick_int(b, a) << 3); }
long and_lsl_x(long a, long b) { return pick_long(a, b) & (pick_long(b, a) << 2); }
int orr_lsr_w(int a, int b) { return pick_int(a, b) | ((unsigned)pick_int(b, a) >> 2); }
long orr_asr_x(long a, long b) { return pick_long(a, b) | (pick_long(b, a) >> 2); }
int eor_asr_w(int a, int b) { return pick_int(a, b) ^ (pick_int(b, a) >> 1); }
long eor_ror_x(long a, long b) { return pick_long(a, b) ^ ((unsigned long)pick_long(b, a) >> 63 | pick_long(b, a) << 1); }

int sub_asr_w(int a, int b) { return pick_int(a, b) - (pick_int(b, a) >> 2); }
long sub_asr_x(long a, long b) { return pick_long(a, b) - (pick_long(b, a) >> 3); }
int sub_lsr_w(int a, int b) { return pick_int(a, b) - ((unsigned)pick_int(b, a) >> 2); }
int orr_asr_w(int a, int b) { return pick_int(a, b) | (pick_int(b, a) >> 2); }
long eor_asr_x(long a, long b) { return pick_long(a, b) ^ (pick_long(b, a) >> 2); }
int eor_lsr_w(int a, int b) { return pick_int(a, b) ^ ((unsigned)pick_int(b, a) >> 2); }
long eor_lsr_x(long a, long b) { return pick_long(a, b) ^ ((unsigned long)pick_long(b, a) >> 3); }
int and_asr_w(int a, int b) { return pick_int(a, b) & (pick_int(b, a) >> 2); }
long and_asr_x(long a, long b) { return pick_long(a, b) & (pick_long(b, a) >> 2); }
int and_lsr_w(int a, int b) { return pick_int(a, b) & ((unsigned)pick_int(b, a) >> 2); }
long and_lsr_x(long a, long b) { return pick_long(a, b) & ((unsigned long)pick_long(b, a) >> 3); }
int and_ror_w(int a, int b) { return pick_int(a, b) & ((unsigned)pick_int(b, a) >> 31 | pick_int(b, a) << 1); }

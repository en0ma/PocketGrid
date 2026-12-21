/* Verifier-1 owned fixture: stack frames, push/pop, spills.
 * Target: arm64-apple-ios17.0, -O0 and -O1. Exercises frame push/pop
 * (stp/ldp x29/x30, sub/add sp), register spills to stack slots, and
 * bounded local arrays.
 */
int stack_many_locals(int a, int b, int c) {
    int l0 = a + 1;
    int l1 = b + 2;
    int l2 = c + 3;
    int l3 = a + b;
    int l4 = b + c;
    int l5 = c + a;
    int l6 = l0 + l1;
    int l7 = l2 + l3;
    int l8 = l4 + l5;
    int l9 = l6 + l7;
    int l10 = l8 + l9;
    int l11 = l10 + a;
    int l12 = l11 + b;
    int l13 = l12 + c;
    int l14 = l13 + l0;
    int l15 = l14 + l1;
    int l16 = l15 + l2;
    int l17 = l16 + l3;
    int acc = l17 + l4;
    acc = acc + l5;
    acc = acc + l6;
    acc = acc + l7;
    acc = acc + l8;
    acc = acc + l9;
    acc = acc + l10;
    acc = acc + l11;
    acc = acc + l12;
    acc = acc + l13;
    acc = acc + l14;
    acc = acc + l15;
    acc = acc + l16;
    acc = acc + l17;
    return acc;
}

int stack_local_array(int n) {
    int buf[8];
    int i;
    int s = 0;
    for (i = 0; i < 8; i++) {
        buf[i] = n + i;
    }
    for (i = 0; i < 8; i++) {
        s = s + buf[i];
    }
    return s;
}

long stack_frame_call(int a, int b) {
    long local = (long)a * (long)b;
    return local + 1;
}

int entry(int a, int b) {
    int s = stack_many_locals(a, b, 3);
    s = s + stack_local_array(a + b);
    s = s + (int)stack_frame_call(a, b);
    return s;
}

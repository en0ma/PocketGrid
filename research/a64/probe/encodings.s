; research-1 owned probe: observed A64 encodings via llvm-mc -show-encoding.
; Reproduce: llvm-mc-18 -triple arm64-apple-ios17.0 -show-encoding probe/encodings.s
.text
; --- arithmetic register/immediate/shifted ---
add w0, w1, w2
add x0, x1, x2
adds w0, w1, w2
sub w0, w1, w2
subs w0, w1, w2
sub x0, x1, x2
add w0, w1, w2, lsl #3
add w0, w1, w2, lsr #2
add w0, w1, w2, asr #2
add x0, x1, x2, lsl #63
sub w0, w1, w2, lsl #1
add w0, w1, #5
add x0, x1, #5, lsl #12
sub w0, w1, #5
sub sp, sp, #16
add sp, sp, #16
sub sp, sp, #0x1, lsl #12
add x29, sp, #0x10
cmp w0, w1
cmp w0, #100
cmn w0, #100
; --- logical ---
and w0, w1, w2
and x0, x1, x2
orr w0, w1, w2
eor w0, w1, w2
ands w0, w1, w2
and w0, w1, w2, lsl #3
orr w0, w1, w2, ror #2
ands w0, w1, w2, asr #1
and w0, w1, #0xff0
orr w0, w1, #0xff
eor w0, w1, #0xff00
and x0, x1, #0xffffffff00000000
ands w0, w1, #0x4
tst w0, w1
tst w0, #0x4
; --- stack pairs ---
stp x0, x1, [sp]
stp x0, x1, [sp, #8]
stp x0, x1, [sp, #-8]!
stp x29, x30, [sp, #0x10]
ldp x0, x1, [sp]
ldp x0, x1, [sp], #8
ldp x0, x1, [sp, #8]!
stp w0, w1, [sp]
ldp w0, w1, [sp], #4
; --- call ---
bl label
blr x8
ret
ret x30
br x3
b label
label:

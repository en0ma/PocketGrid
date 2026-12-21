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
; --- ad-hoc words quoted in research/a64/*.md (re-run 2026-12-21, research-1) ---
add x0, x1, #0, lsl #12
add w0, w1, #4096
add sp, sp, #4096
and w0, w1, w2, lsr #2
and w0, w1, w2, ror #31
and x0, x1, x2, ror #63
ands x0, x1, x2, lsr #63
ands w0, w1, #0x55555555
ands x0, x1, #0xffffffff
and x0, x1, #0xff
and x0, x1, #0xffffffff00
orr x0, x1, #0x8000000000000000
and w0, w1, #0x80000000
eor w0, w1, wzr
stp x0, x1, [sp, #504]
stp x0, x1, [sp, #-512]
stp w0, w1, [sp, #252]
ldp w0, w1, [sp, #-4]!
stp w0, w1, [sp, #-256]
blr xzr
ret x0
ret xzr
br xzr
; --- stack.md section 1 W-form SP adjust + arithmetic.md section 4 bounds (FLAG4 probe 2026-12-21) ---
add w0, wsp, #16
add wsp, wsp, #16
sub w0, wsp, #16
add w0, wsp, #4096
add w0, w1, w2, lsl #31
add x0, x1, x2, lsr #63

; research-1 owned probe: offending lines quoted in research/a64/*.md fail-closed notes.
; Reproduce: llvm-mc-18 -triple arm64-apple-ios17.0 probe/rejections.s > probe/rejections.txt 2>&1
; Raw errors captured verbatim in probe/rejections.txt (exit nonzero expected).
.text
; arithmetic.md section 4/6
add w0, w1, w2, ror #3
add w0, w1, w2, lsl #32
add x0, x1, x2, lsr #64
; logical.md section 3/4
orr w0, w1, w2, ror #32
and w0, w1, w2, ror #63
and x0, x1, x2, lsl #64
and w0, w1, #0x1ff1ff
and x0, x1, #0xffffffffffffffff
eor w0, w1, #0
and w0, w1, #0xffffffff
; stack.md section 3 note 5
stp x0, x1, [sp, #512]
stp x0, x1, [sp, #505]
stp x0, x1, [sp, #-513]
stp x0, x1, [sp, #3]
ldp x0, x1, [sp, #-9]!
stp w0, w1, [sp, #256]
stp w0, w1, [sp, #254]
; call.md sections 1/2/5
blr sp
bl #-1
; stack.md section 1 WZR-operand rejection (FLAG4 probe 2026-12-21)
add w0, wzr, #16

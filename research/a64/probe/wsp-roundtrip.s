; research-1 owned probe: W-form SP-adjust round-trip (stack.md section 1 note 1 evidence)
; Reproduce: llvm-mc-18 -triple arm64-apple-ios17.0 -filetype=obj research/a64/probe/wsp-roundtrip.s -o /tmp/wsp.o
;            llvm-objdump-18 -d /tmp/wsp.o > research/a64/probe/wsp-roundtrip.txt
.text
add w0, wsp, #16
add wsp, wsp, #16
sub w0, wsp, #16
add w0, wsp, #4096
add wsp, wsp, #16

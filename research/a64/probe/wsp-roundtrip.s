; research-1 owned probe: W-form SP-adjust round-trip (stack.md section 1 note 1 evidence)
; probe commit 734123ee45d94afabd9d56a7fcdceefd38a3011d (R1 pc-5tj.1 FLAG4 fix)
; Reproduce: llvm-mc-18 -triple arm64-apple-ios17.0 -filetype=obj research/a64/probe/wsp-roundtrip.s -o /tmp/wsp.o
;            llvm-objdump-18 -d /tmp/wsp.o > research/a64/probe/wsp-roundtrip.txt
.text
add w0, wsp, #16
add wsp, wsp, #16
sub w0, wsp, #16
add w0, wsp, #4096
add wsp, wsp, #16

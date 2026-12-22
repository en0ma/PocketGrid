# Offline acceptance audit

## R2: surviving work, not a recreated missing SHA

Published a9d638e6e7cf4d06b2704494958f77d6f9e990d5 contains BOTH research/objc-macho and research/multi-function. The former includes objc-abi.md, macho-loading.md, citations, owned greeter/answer/entry fixtures, executable fixtures, build and dump probes, and recorded digests. The latter records the canonical 608-byte object (SHA256 95c10153b671ce195a0ac15c844a497603fba1bf290dd11c0dd0d7337adca61e), clang -target arm64-apple-ios17.0 -O1 -c multi.c -o multi.o, expected entry(0)=14 and entry(19)=52. No duplicate inventory is warranted. The missing 51ef514 object remains unavailable; its delta is unknown.

Sources: [Objective-C inventory](https://github.com/en0ma/PocketGrid/blob/a9d638e6e7cf4d06b2704494958f77d6f9e990d5/research/objc-macho/README.md), [multi-function inventory](https://github.com/en0ma/PocketGrid/blob/a9d638e6e7cf4d06b2704494958f77d6f9e990d5/research/multi-function/README.md).

## Acceptance gaps

* E2 reconstructed helper interfaces and tests are new work, not the exact lost 227683f. Pair alignment is a conservative laboratory restriction, not a universal architectural requirement. Offset argument ordering is a new interface choice. Independent exact-SHA review remains required.
* E3 current object_execution.py handles scalar unsigned-offset LDR/STR and absolute BL/RET, but has no STP/LDP, indexed scalar execution or LSL dispatch. Compiler-backed mission acceptance therefore remains open. Do not infer end-to-end acceptance from the helper tests.
* R2 existing inventory covers pc-3tk.1 and pc-ocf.2 topics; native Apple runtime observations and missing delta remain unverified. Historical generic struct-return documentation must not be treated as proof of ARM64 objc_msgSend_stret availability.
* E1 decoder, E4 fixture execution, V1/V2 exact candidate review, Foundation candidate and infrastructure oversight still require individual acceptance checks. No ledger decisions approved here.
* No merge, inference, seal or release authorized.

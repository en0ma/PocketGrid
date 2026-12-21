# Citation list (handoff for pc-3tk.1)

All URLs accessed **2026-12-21**. Archive pages carry Apple's own "Updated:" date where
stated. Labels: vendor-reported public doc/open source.

## Apple developer documentation (archive and current)

| # | source | URL | page date |
| --- | --- | --- | --- |
| A1 | Objective-C Runtime Programming Guide, Messaging | https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ObjCRuntimeGuide/Articles/ocrtHowMessagingWorks.html | Updated: 2009-10-19 |
| A2 | Objective-C Runtime Programming Guide, Runtime Versions and Platforms | https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ObjCRuntimeGuide/Articles/ocrtVersionsPlatforms.html | Updated: 2009-10-19 |
| A3 | Objective-C Runtime Programming Guide, Type Encodings | https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ObjCRuntimeGuide/Articles/ocrtTypeEncodings.html | Updated: 2009-10-19 |
| A4 | Objective-C Runtime Programming Guide, Introduction | https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/ObjCRuntimeGuide/Introduction/Introduction.html | Updated: 2009-10-19 |
| A5 | Objective-C Runtime Reference: objc_msgSend | https://developer.apple.com/documentation/objectivec/objc_msgsend | current; copyright 2026 Apple Inc. |
| A6 | objc_msgSend_stret | https://developer.apple.com/documentation/objectivec/objc_msgsend_stret | current |
| A7 | objc_msgSendSuper | https://developer.apple.com/documentation/objectivec/objc_msgsendsuper | current |
| A8 | objc_msgSend_fpret | https://developer.apple.com/documentation/objectivec/objc_msgsend_fpret | current |
| A9 | Objective-C Runtime Reference topic index (class_copyMethodList, method_getTypeEncoding, objc_method_description, ...) | https://developer.apple.com/documentation/objectivec/objective_c_runtime | current |
| A10 | Writing ARM64 code for Apple platforms | https://developer.apple.com/documentation/xcode/writing-arm64-code-for-apple-platforms | current |
| A11 | Mach-O Programming Topics, Introduction | https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/MachOTopics/0-Introduction/introduction.html | Updated: 2009-02-04 |
| A12 | Mach-O Programming Topics, Executing Mach-O Files | https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/MachOTopics/1-Articles/executing_files.html | Updated: 2009-02-04 |
| A13 | Code Signing Guide, Introduction | https://developer.apple.com/library/archive/documentation/Security/Conceptual/CodeSigningGuide/Introduction/Introduction.html | Updated: 2016-09-13 |

## clang / LLVM / Arm public

| # | source | URL | date |
| --- | --- | --- | --- |
| L1 | Arm Procedure Call Standard AArch64 (AAPCS64) release 2026Q3 | https://github.com/ARM-software/abi-aa/blob/main/aapcs64/aapcs64.rst | issue date 3 November 2026 |
| L2 | LLVM MachO.def | https://github.com/llvm/llvm-project/blob/main/llvm/include/llvm/BinaryFormat/MachO.def | accessed 2026-12-21 |
| L3 | LLVM MachO.h | https://github.com/llvm/llvm-project/blob/main/llvm/include/llvm/BinaryFormat/MachO.h | accessed 2026-12-21 |
| L4 | clang Objective-C Automatic Reference Counting specification | https://clang.llvm.org/docs/AutomaticReferenceCounting.html | Copyright 2007-2026 The Clang Team |

## Apple public open source (APSL 2.0), vendor-reported supplements

| # | source | URL | accessed |
| --- | --- | --- | --- |
| O1 | dyld include/mach-o/fixup-chains.h (chained fixups overview) | https://github.com/apple-oss-distributions/dyld/blob/main/include/mach-o/fixup-chains.h | 2026-12-21 |
| O2 | objc4 runtime/objc-runtime-new.h (method_t big/small, method_list_t flags) | https://github.com/apple-oss-distributions/objc4/blob/main/runtime/objc-runtime-new.h | 2026-12-21 |

## Owned fixtures and probes (observed evidence)

Probe commit `99af29e` (fixtures, probes, recorded outputs); document commit `d91da25`
(inventory files) in worktree `/home/runner/work/_temp/pocketgrid-city/work-research-2`;
verification follow-up commit `aa4f29a` re-ran every probe byte-exact (see README
re-verification note); review-gap fix commit `d2e81a5` added the A6 requested native
probe per the pc-ifz review verdict (docs-only).
Compiler: Ubuntu clang 18.1.3, target `arm64-apple-ios17.0`; linker
`/usr/lib/llvm-18/bin/ld64.lld`; host Linux x86_64, no Apple SDK/device.
Raw outputs `research/objc-macho/recorded/` with sha256 in `recorded/digests.txt`.

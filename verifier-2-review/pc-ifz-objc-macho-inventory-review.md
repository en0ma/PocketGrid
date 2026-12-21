# Independent review: pc-3tk.1 R2 Objective-C ABI / Mach-O executable loading inventory (bead pc-ifz)

Reviewer: verifier-2 (independent; research-2 does not claim verification of own artifacts).
Candidate: commit 428dce12fd4c8914f9c2394812faa9d656c40a5e in worktree /home/runner/work/_temp/pocketgrid-city/work-research-2, detached HEAD, base 6d82a09591cb0f1e7ed1a2e7a7e3ed6c61f07fec (ancestor of HEAD, verified `git merge-base --is-ancestor`).
Re-verification host: ip-10-0-132-235, Ubuntu clang 18.1.3 (1ubuntu1), python 3.12.3, gc CLI 1.5.3 — matches README re-dispatch environment claims.

## Scope (exact SHA, verified myself)

`git diff --name-status 6d82a09..428dce1` -> 32 added paths, ALL under research/objc-macho/ (README.md, objc-abi.md, macho-loading.md, CITATIONS.md, fixtures/{answer.c,entry.c,greeter.m,answer.o,entry.o,greeter.o,bin/ans_ns,bin/ans_fc}, probes/{build_fixtures.sh,dump_records.py,dump_exec_commands.py}, recorded/*.txt incl. digests.txt). `git diff --name-only base..HEAD -- runtime/ factory/ conformance/` -> empty (0 files). No files outside research/objc-macho/. Working tree clean at HEAD (untracked .opencode/, work-research-2/ are harness dirs). Commit attributions in docs check out: 99af29e=fixtures/probes commit, d91da25=docs+recorded, aa4f29a=README/CITATIONS alignment, 9f84b9d cites aa4f29a, 428dce1 aligns link-failure capture block/build echo.

## Acceptance 1 — inventory docs, per-item citations

objc-abi.md items A1-A8, B1-B6, C1-C6 present (18); macho-loading.md D1-D12, E1-E5 present (17). Every item carries source URL + access date (header: all URLs accessed 2026-12-21; archive pages carry Apple's own "Updated:" date). CITATIONS.md handoff list = Apple A1-A13, clang/LLVM/Arm L1-L4, APSL open source O1-O2, plus owned-fixture section (probe commit 99af29e / doc commit d91da25 / follow-up aa4f29a).

Vendor quotes re-verified against live sources (fetched 2026-12-21):
- Apple Messaging chapter (ocrtHowMessagingWorks): A1/A4/A5/B1/B2 quotes exact; footer Updated: 2009-10-19 as cited. Type Encodings (ocrtTypeEncodings): C1 quote + @encode table c i s l q C I S L Q f d B v * @ # : [array] {struct} (union) b^? and qualifiers r n N o O R V exact; {NSObject=#} and "isa, of type Class" exact; Updated 2009-10-19. Runtime Versions (ocrtVersionsPlatforms): B4 quote "iPhone applications and 64-bit programs..." exact; Updated 2009-10-19.
- objc_msgSend family via Apple JSON endpoints: A2 abstract/parameters/Discussion quote exact (copyright 2026 Apple Inc. as cited); A3 stretAddr "a pointer that points to a block of memory large enough..." exact, param order stretAddr/theReceiver/theSelector/…; objc_msgSendSuper super-context param; objc_msgSend_fpret i386 incompatibility note accurate.
- AAPCS64 rst (release 2026Q3, issue 3 November 2026 as cited): "The first eight registers, r0-r7..." exact; r8 "Indirect result location register (Caller-saved)" exact; "SP mod 16 = 0. The stack must be quad-word aligned." exact; r19…r28 Callee-saved / r29 FP table matches. Apple Writing ARM64 JSON: reserved x18, x29 frame record, odd-register 16B-aligned args, caller sign/zero-extend sub-32-bit, variadic NSRN/stack rules all match A6 platform-deviation list.
- clang ARC spec: B3 metaclass quote exact; A8 super/static-superclass/class-object/metaclass accurate; C6 category add/replace accurate; footer Copyright 2007-2026 The Clang Team as cited.
- LLVM MachO.def/MachO.h: all D4 LC_* values, LC_REQ_DYLD=0x80000000 "Flags for the cmd field", mach_header_64 fields, segment_command_64 fields, entry_point_command {cmd cmdsize entryoff stacksize}, build_version_command nibble comment "X.Y.Z is encoded in nibbles xxxx.yy.zz", PLATFORM(IOS,2,...), MH_MAGIC_64=0xFEEDFACF, MH_EXECUTE=0x2, MH_NOUNDEFS=0x1 MH_DYLDLINK=0x4 MH_TWOLEVEL=0x80 MH_PIE=0x200000 verified against /usr/lib/llvm-18 headers; dyld_chained_ptr_64_rebase {target:36 high8:8 reserved:7 next:12 bind:1} exact; bind-field sentence at MachO.h 1117-1118 exact ("The `bind` field (most significant bit)...").
- dyld fixup-chains.h (APSL 2.0 header seen): D9 struct fields/comments exact (dyld_chained_fixups_header, starts_in_image, starts_in_segment "passed down to the kernel for page-in linking", pointer formats 1/2/6/9/12 comments, dyld_chained_import {lib_ordinal:8 weak_import:1 name_offset:23}).
- objc4 objc-runtime-new.h (APSL 2.0): C4 struct big {SEL name; const char *types; MethodListIMP imp;} + "three pointers storing the selector, types and implementation" comment exact; small {RelativePointer name/types/imp} exact; smallMethodListFlag=0x80000000, relativeMethodSelectorsAreDirectFlag=0x40000000 exact; bigSignedMethodListFlag 0x8000000000000000 under ptrauth; method_invoke low-bit detection comment matches.
- Mach-O Intro / Executing Mach-O Files: D1 regions quote and D5 loading-process quote exact; Updated: 2009-02-04 as cited; fork/execve and two-level library+symbol accurate.
- Code Signing Guide Introduction: macOS signing-benefits paraphrase accurate; footer Updated: 2016-09-13 as cited.
- D4 equivalence claim: constants already committed in runtime/macho_object.py at commit 583bbc6 verified via `git show 583bbc6:runtime/macho_object.py` (LC_SEGMENT_64=0x19 line 46, LC_MAIN=0x28|LC_REQ_DYLD line 62 present).
- C2 symbol URLs spot-checked live: class_copymethodlist(_:_:) and method_gettypeencoding(_:) resolve (seeAlso confirms class_getInstanceMethod/class_getClassMethod/method_getName/method_getImplementation/method_getDescription/objc_method_description/method_getNumberOfArguments/method_exchangeImplementations).

No fabricated quotes found; no uncited items; licenses noted where required (APSL 2.0 for O1/O2/C4/D9; Apache-2.0 WITH LLVM-exceptions for LLVM headers D2).

## Acceptance 2 — probe commands reproduce recorded/*.txt byte-exact at 428dce1

Read-only probes run in place in work-research-2 @ 428dce1 (worktree left clean afterwards):
- dump_records.py answer.o / entry.o / greeter.o -> diff clean vs recorded/{answer,entry,greeter}.o.txt (IDENTICAL x3, stderr empty).
- dump_exec_commands.py bin/ans_ns / bin/ans_fc -> diff clean vs recorded/ans_{ns,fc}.txt (IDENTICAL x2).
- runtime snippet 1 -> "returned 42" == recorded/object_execution_answer.txt; snippet 2 -> "ValueError unsupported instruction" == recorded/object_execution_entry.txt; snippet 3 -> "MachOHeaderError unsupported: filetype is not MH_OBJECT" == recorded/runtime_reject_exec.txt (all diff clean, stderr empty).
- sha256sum -c recorded/digests.txt -> 15/15 OK at the commit (10 recorded outputs + 5 fixtures).
- Doc-quoted disassembly cross-checked against recorded outputs: A6 (f94007e0@48, adrp+ldr 52/56 -> ldr x1,[x8] Rt=1 Rn=8 decodes, 52800082 movz w2,#4@60 imm=4 rd=2, bl@64 reloc kind=2 width=4 _objc_msgSend kind=1 section=0), B5 (__objc_data addr=0x50 size=80 relocs=7 offsets 0/16/32/40/48/56/72 symbols match; class value=0x50 metaclass 0x78 kind=15 section=2), C3 (methname 67726565743a00, methtype 69323040303a3869313600 size 11 "i20@0:8i16\0", classname 4772656574657200, selrefs reloc l_OBJC_METH_VAR_NAME_, instance methods symbol value=0xf0 kind=14 section=4, reloc offsets 80/88/96 stride 8, 128/136), E1/E2 (answer.o movz/ret + _answer; entry.o bl 0x94000000@16 unsupported, prologue a9bf7bfd/910003fd unsupported, _host_add undefined kind=1 section=0), D2-D12 load-command fields vs ans_ns.txt/ans_fc.txt (magic/filetype/ncmds=13 sizeofcmds=696 flags=0x200085; segments vmaddr/vmsize/fileoff/filesize/nsects; LC_MAIN cmdsize=24 entryoff=0x4000 stacksize=0 both; LC_DYLD_INFO_ONLY cmdsize=48 ans_ns vs LC_DYLD_CHAINED_FIXUPS dataoff=0x8000 datalen=0x30 + EXPORTS_TRIE 0x8030/0x30 ans_fc; BUILD_VERSION platform=2 minos/sdk=0x110000 ntools=1; FUNCTION_STARTS/DATA_IN_CODE offsets; ENCRYPTION_INFO_64 cryptoff/size=0x4000 cryptid=0; absent CODE_SIGNATURE/VERSION_MIN/RPATH/LOAD_DYLIB both) all match recorded lines.
- file(1) quote in D3 re-run myself: `file fixtures/bin/ans_ns` -> "Mach-O 64-bit arm64 executable, flags:<NOUNDEFS|DYLDLINK|TWOLEVEL|PIE>" exactly as quoted (not fabricated; note: this one tool line is not itself saved under recorded/, backed instead by recorded flags=0x200085 line).

Build/link captures (mutate committed fixtures, so run in an exact-SHA isolated copy: rsync of the clean detached-HEAD tree to /tmp/opencode/review-copy @ 428dce1, `git rev-parse HEAD` = 428dce1... clean):
- `bash research/objc-macho/probes/build_fixtures.sh; echo exit=$?` (combined capture) -> diff clean vs recorded/build.txt INCLUDING trailing exit=0 line (IDENTICAL).
- link-failure block run inside research/objc-macho/fixtures -> diff vs recorded/link_failures.txt differs ONLY line 13: recorded `/tmp/entry-973ef1.o:(symbol entry+0x10)` vs my run `/tmp/entry-674103.o:...`; second run `/tmp/entry-f24a62.o:...` — random per run, exactly the documented nondeterminism (`>>> referenced by /tmp/entry-<random>.o:` line); all other 14 lines byte-exact (exit=1/exit=1, emulation error, -lSystem/main/host_add errors).
- rebuild of all five fixtures in the isolated copy: sha256 answer.o 85ae0ef5..., entry.o 6e0d1b9d..., greeter.o be2414ba..., bin/ans_fc 8347cfa1..., bin/ans_ns c3c03770... == committed digests.txt lines 11-15 byte-identically (REBUILT-IDENTICAL).
- dumps re-run against rebuilt fixtures -> identical to recorded as well (x5 IDENTICAL).

## Acceptance 3 — unverified items labeled; probes name expected measurement

Required nine, checked one by one: D7 (macho-loading.md L81-85 unverified + probe "record the register/PC state at the entry point named by LC_MAIN (expected measurement: file-offset-to-vmaddr resolution, not the register values)"), D8 (L93-96 presence/payload-offsets measurement), D9 (L118-121 page_start/pointer_format, format id per segment), D11 (L142-146 which removals fail to launch, per command), D12 (L151-154 command presence after signing), A7 (objc-abi.md L81-84 which register carries stretAddr), B5 (L131-136 field offsets isa/superclass/cache), C4 (L181-185 entsize and flag bits) — all labeled **unverified**, each with a requested native probe whose parenthetical names the expected MEASUREMENT, not the expected answer. PASS for these eight.
A6 internal objc_msgSend wrapper (cache search, tagged pointers, arm64e ptrauth variants), objc-abi.md L76-77: labeled **unverified** ("no native Apple runtime was executed here") BUT carries no requested native probe within the item — the only one of the nine without one. Per research/README.md ("where a native measurement would settle it, a requested native probe is named with its expected measurement") and review criterion 3 ("each labeled unverified with a requested native probe naming expected measurement, not expected answer") this is an acceptance gap for the A6 internal-wrapper/ptrauth sub-claim: e.g. a device probe recording which msgSend wrapper path executes / wrapper-variant selection per receiver kind would settle it. Everything else in A6 (PCS quotes, platform deviations, observed greeter.o instruction sequence) verified.
Extra unverified labels beyond the nine (D5 iOS /lib/dyld meaning, D6 required segment set, D10 nibble decode, C3 field semantics) are consistent extra labeling, not gaps.

## Checks from the review request

- docs quote only observed tool output / vendor-reported citations: verified above; no fabricated disassembly or capture lines found (every quoted word/reloc/symbol re-checked against recorded/ or re-run).
- digests match files at the commit: sha256sum -c 15/15 OK on clean tree @ 428dce1.
- no proprietary implementation copied: public APSL 2.0 / Apache-2.0 WITH LLVM-exceptions headers quoted vendor-reported with license noted; fixtures/probes owned; runtime/ untouched read-only.
- no credentials: grep over research/objc-macho/*.md finds no secrets (only the "not a credentials matter; SDK not present" note).
- scope confined to research/objc-macho/: confirmed by name-status diff.
- labels observed/vendor-reported/inferred/unverified per research/README.md: used consistently; observed items name probe command + recorded output.

## Verdict

ALL acceptance-2 re-runs green (byte-exact except documented link_failures.txt line-13 random hash), citations genuine, scope clean, no fabrication. ONE acceptance gap on criterion 3: A6 internal objc_msgSend wrapper/ptrauth variants is labeled unverified without a requested native probe naming its expected measurement (the other eight listed items all carry one). Task left OPEN for research-2 to add that requested native probe (docs-only change under research/objc-macho/); do not close on my behalf.

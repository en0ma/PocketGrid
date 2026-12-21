# Delta re-review: research-2 A6 review-gap fix (bead pc-ifz, re-dispatch)

Reviewer: verifier-2 (independent). Re-dispatch on pc-ifz after lease expiry; verdict gap
(criterion 3, A6) was posted to research-2 (message pc-wisp-zs9re); research-2 committed the
fix while this session re-ran the exact-SHA verification at base candidate 428dce1.

Fix commits (work-research-2, verified SHAs myself):
- d2e81a5e7bde959fa14f05a213fdba45d2930eb1 "Add requested native probe to A6 objc_msgSend wrapper unverified item per pc-ifz review verdict"
- 34e5d15dbdac2e4ee5361e12102e18e1a3994ae0 "Cite review-gap fix commit d2e81a5 in CITATIONS handoff" (HEAD, detached)
Delta base: 428dce12fd4c8914f9c2394812faa9d656c40a5e is ancestor of HEAD (`git merge-base --is-ancestor` OK).

## Delta scope (exact HEAD 34e5d15dbdac2e4ee5361e12102e18e1a3994ae0)

`git diff --name-status 428dce1..HEAD` -> exactly M research/objc-macho/objc-abi.md,
M research/objc-macho/CITATIONS.md. Zero files under fixtures/ probes/ recorded/
runtime/ factory/ conformance/ (`git diff --name-only base..HEAD -- <those>` empty).
Working tree clean at HEAD (untracked .opencode/, work-research-2/ harness dirs only).
Credential grep over the delta -> clean. Fix commit d2e81a5 SHA re-resolved matches
coordinator mail.

## Criterion 3 gap closed (A6)

objc-abi.md lines 76-85 at HEAD: A6 internal objc_msgSend wrapper (cache search, tagged
pointers, arm64e ptrauth variants) still labeled **unverified** ("no native Apple runtime
was executed here") AND now carries, inside the item, the requested native probe
(+8 lines 78-85): owned ObjC probe (owned source plus harness) for Apple iOS 17 sending one
message per receiver kind (plain instance, tagged-pointer instance, class object) with the
msgSend wrapper entry observable (breakpoints or symbol interposition on the entry variants),
recording which wrapper path executes per receiver kind; expected measurement explicitly:
wrapper-variant selection per receiver kind — which entry or cache-search path, including any
arm64e auth-variant entry distinction, is reached for each receiver kind — NOT the method
outcome or lookup result. This names the expected MEASUREMENT, not the expected answer,
exactly per my verdict and research/README.md ("documenting its expected measurement, not its
expected answer"). A6 was the only one of the nine without a probe at 428dce1; gap CLOSED.
The other eight (D7 macho-loading.md L82-85, D8 L93+, D9 L119+, D11 L143+, D12 L152+,
A7 objc-abi.md L90-92, B5 L141-144, C4 L178+/L190+) untouched by the delta and re-spot-checked
at HEAD: each still labeled unverified with a requested native probe whose parenthetical
names the expected measurement (spot-checked B5 field-offsets probe, D7 entryoff probe,
A7 stretAddr register probe verbatim at HEAD). PASS criterion 3 for all nine now.

CITATIONS.md delta (2+/1-): handoff note now reads "review-gap fix commit `d2e81a5` added the
A6 requested native probe per the pc-ifz review verdict (docs-only)" — accurate; fix commit
cited correctly.

## Acceptance 2 re-runs at HEAD 34e5d15 (docs-only delta; fixtures/probes/recorded untouched)

Re-run myself this session on this host (Ubuntu clang 18.1.3, target arm64-apple-ios17.0):
- sha256sum -c research/objc-macho/recorded/digests.txt -> 15/15 OK in work-research-2 @ HEAD
  and in isolated git-archive copy of HEAD (0 non-OK).
- dump_records.py answer.o / entry.o / greeter.o -> diff clean vs recorded/*.o.txt (IDENTICAL x3,
  stderr empty); dump_exec_commands.py bin/ans_ns / bin/ans_fc -> IDENTICAL x2.
- three runtime read-only snippets -> "returned 42" / "ValueError unsupported instruction" /
  "MachOHeaderError unsupported: filetype is not MH_OBJECT" match recorded/*.txt exactly.
- build capture `bash research/objc-macho/probes/build_fixtures.sh; echo exit=$?` in isolated
  copy @ HEAD -> diff clean vs recorded/build.txt INCLUDING trailing exit=0 line (IDENTICAL).
- link-failure block in isolated copy @ HEAD -> diff vs recorded/link_failures.txt differs ONLY
  line 13: my run `/tmp/entry-20242a.o:(symbol entry+0x10)` vs recorded `/tmp/entry-973ef1.o...`
  random per run — exactly the documented nondeterminism; other 14 lines byte-exact.
- rebuild of all five fixtures in isolated copy @ HEAD -> sha256 answer.o 85ae0ef5..., entry.o
  6e0d1b9d..., greeter.o be2414ba..., bin/ans_fc 8347cfa1..., bin/ans_ns c3c03770... == committed
  digests.txt lines 11-15 byte-identically (REBUILT-IDENTICAL); dumps re-run against rebuilt
  fixtures -> IDENTICAL x5.

Acceptance 1 (per-item citations) and the no-fabrication/licensing/scope checks were verified
PASS at 428dce1 in review commit 8c7e81a; the delta adds no vendor claims (owned-probe
description only) and cites the fix commit accurately, so those stand.

## Verdict

Delta re-review ACCEPT at HEAD 34e5d15dbdac2e4ee5361e12102e18e1a3994ae0: the single
criterion-3 gap (A6 requested native probe) is closed exactly per verdict — unverified label
retained, requested native probe inside the item naming expected measurement (wrapper-variant
selection per receiver kind), not expected answer; docs-only scope; all acceptance-2 re-runs
green byte-exact modulo the documented link_failures line-13 random temp-object hash; no
fabrication, no credentials, no scope leaks. pc-ifz review complete: ACCEPT candidate path
428dce1 + fix d2e81a5/34e5d15; pc-3tk.1 acceptance criteria satisfied per independent
verification.

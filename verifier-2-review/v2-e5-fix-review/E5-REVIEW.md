# Independent re-verification E5 pc-5tj.7 fail-closed fixes F1-F4 (bead pc-q7v)

Reviewer: verifier-2 (independent; verdict posted on pc-q7v notes, bead closed ACCEPT).
Candidate: fix commit 444c59522d2788f3cacd0ffac1b44e4382941674 in work-engineer-3 (detached e8da1bb + 1),
runtime/arm64_calls.py + factory/test_arm64_calls.py additions only.

## Scope (content-verified)

`git diff e8da1bb..444c595 --stat` -> exactly runtime/arm64_calls.py and factory/test_arm64_calls.py
(2 files, 106 insertions, 1 deletion; test file purely additive, 0 deletions). No edits to
runtime/arm64_decode.py, runtime/arm64_memory.py, runtime/object_execution.py or other roles' files;
docstrings unchanged. Fixed helper sha256 ae7c3b7afbcdab66539faaf68db9e896740a94f4fcf4858fb7bc41465e1bdb6c
matches work-engineer-3@444c595 runtime/arm64_calls.py; verifier-2 candidate runtime/arm64_calls.py is
byte-identical to pre-fix e8da1bb (sha256 04c7c3d63748531074f8dd319718c673f5a62d680902dcb90711aefb29450ae3),
so the content-verified swap = pre-fix + fix hunks only (scratch diff root-pre vs root-fixed: only
_check_registers guard in save_link/restore_link, branch_link range check, resolve_relocation window check).

## Reproduce-first baseline (pre-fix helpers, verifier-2 candidate d69b9c6)

`python3 verifier-2-review/v2-malformed-input/probe_v2_malformed.py` from work-verifier-2 ->
TOTAL 361 NONPASS 6, lines identical to committed battery-output.txt (save_link/restore_link short
registers OTHER:IndexError; branch_link return_at=-1 and 2**64 NOEXC; return_at=-5 NOTE wraps
reg30=2**64-5; resolve_relocation site outside section data offset=64 NOEXC).

## Per-finding before/after (repro_findings.py <root>; outputs repro-before-prefix.txt / repro-after-fixed.txt)

F1 off=-4/-8 before NOEXC target 4104 silent -> after ValueError "relocation site outside section data"
(external and section-relative ext=False). F2 off=64/68 before NOEXC -> after ValueError; off=60
last-instruction site still resolves 4104; unaligned ordering preserved (62/63/65/-2 raise unaligned first,
before and after). F3 before -1/-5/-(1<<63)/2**64/(2**64)+7/1<<70 accepted silently mutating reg30 ->
after ValueError "invalid return address" on every reject with reg30 untouched; boundaries 0 -> 0,
2**64-1 -> 2**64-1, 0x1004 -> 4100 accepted before and after. F4 before save_link short IndexError
(LinkSave unconsumed) / restore_link short IndexError AFTER consuming (len 0, saved 99 lost, valid
restore-31 then underflow ValueError) -> after ValueError "registers too short" before consuming/saving:
rejected save len 1 unchanged, rejected restore len 1 with saved 99 intact, restore-31 afterwards
returns reg30=99. Non-sequence registers None/5 -> TypeError, 'regs' -> IndexError before; after
ValueError invalid registers / registers too short fail-closed.

## Battery against fixed helpers

Unadapted battery crashes at probe line 171 `branch_link(regsb2, -5)` raising ValueError invalid
return address (battery-unadapted-crash-prefixfix.txt) proving the F3 fix raises exactly at the gap
observation line. Adapted battery (only the two sanctioned observation-line adaptations: restore_link
short-registers any-exception recording -> ValueError PASS; unguarded return_at=-5 NOTE -> ValueError
PASS; copy committed as probe_v2_malformed_e5fixed_adapted.py pointing at the scratch fixed root)
-> TOTAL 361 NONPASS 0 (battery-adapted-fixed.txt). Same adapted battery against pre-fix helpers still
TOTAL 361 NONPASS 6 (restore_link line OTHER:IndexError; -5 line NOTE accepted silently) - adaptations
did not weaken detection.

## Tests

At 444c595 worktree: python3 -m unittest factory.test_arm64_calls -> 50 OK (40 existing E3 green;
baseline e8da1bb factory.test_arm64_calls 40 OK unchanged); PYTHONPATH=factory form 50 OK; full suite
PYTHONPATH=. discover -s factory -p 'test_*.py' -> 172 OK vs baseline e8da1bb 162 OK (+10 new, unchanged).
New reject-case tests against pre-fix helpers: FAILED failures=5 errors=2 mapping exactly F1-F4 rejects
(SiteWindowFailClosedTests negative-aligned/section-relative/at-end/past-end; BranchLinkRangeFailClosedTests
out-of-range; RegisterGuardFailClosedTests save/restore short) while boundary/last-instruction/round-trip
guards pass pre-fix (acceptance unchanged).

## verifier-2 candidate consumers with fixed helpers swapped (scratch candroot)

discover -s factory -> 209 OK; focused PYTHONPATH=factory factory.test_arm64_decode factory.test_arm64_memory
factory.test_arm64_calls factory.test_object_execution -> 95 OK; e2e verifier-2-review/v2-integration probe
ALL-E2E-OK (internal-bl-leaf/nested, mem roundtrip, reloc-section-relative-branch green with fixed helpers) -
baseline compiled-guest behaviors untouched, no engine edits needed.

## Unsupported (unchanged by 444c595, outside recorded F1-F4 scope, reported explicitly)

Immutable tuple full-length register sequences still raise TypeError "'tuple' object does not support item
assignment" on restore_link and branch_link; save_link on tuple succeeds read-only - identical before/after
the fix commit (F4 recorded short sequences only; mutable list registers supported path). Left unfixed to
keep E5 scope exactly F1-F4; recorded unsupported, not silently passing; may fold into V2 battery separately
if maintainer directs.

Verdict: ACCEPT (posted on pc-q7v notes; bead closed citing the verdict).

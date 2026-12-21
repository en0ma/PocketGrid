# V3 fold: accepted E5 fail-closed helpers F1-F4 into engine candidate d69b9c6 (bead pc-6pp)

Folded by: verifier-2 (fold execution; independent review requested separately, verdict not claimed by implementer).
Base: engine candidate d69b9c69842c45275e9f51e403a465414053e88c (pc-hm7 ACCEPT verifier-1, evidence 91ee255 work-verifier-1) with pc-q7v ACCEPT evidence commit 45535d8 on top; fix source commit 444c59522d2788f3cacd0ffac1b44e4382941674 work-engineer-3 (pc-q7v ACCEPT verifier-2 verdict 45535d8). Both dependencies closed ACCEPT before folding (pc-hm7 13:45Z, pc-q7v 13:51Z).

## Swap content verification (byte-identical)

- runtime/arm64_calls.py <- work-engineer-3@444c595 exactly: `git show 444c595:runtime/arm64_calls.py | sha256sum` = ae7c3b7afbcdab66539faaf68db9e896740a94f4fcf4858fb7bc41465e1bdb6c; folded worktree file sha256 identical (ae7c3b7...). Matches the pc-q7v accepted fixed-helper digest cited in bead pc-6pp.
- factory/test_arm64_calls.py <- accepted 444c595 version content-identical: `git show 444c595:factory/test_arm64_calls.py | sha256sum` = ae197aafdd694f83a5f4419225ae9aab21710ff7f637c67cc1c4528121c7e637; folded worktree file sha256 identical. Pre-fold engine candidate carried the pre-fix e8da1bb-identical test file (git diff e8da1bb d69b9c6 -- factory/test_arm64_calls.py empty), i.e. the E5 reject-case tests were absent; the fold restores exactly the accepted version.
- Working-tree delta vs pre-fold HEAD (45535d8): `git diff HEAD --stat` = factory/test_arm64_calls.py 87 insertions, runtime/arm64_calls.py 20 insertions 1 deletion only; runtime/object_execution.py, runtime/arm64_decode.py, runtime/arm64_memory.py and every other path untouched (diff empty). No other edits; no engine edits needed (pc-q7v scratch candroot finding reconfirmed on the folded tree below).

## Post-fold verification (folded worktree, all green)

- factory.test_arm64_calls focused: 50 OK (40 existing E3 green + 10 new E5 reject-case) -> calls-focused-postfold.txt; PYTHONPATH=factory form identical count.
- focused four modules factory.test_arm64_decode factory.test_arm64_memory factory.test_arm64_calls factory.test_object_execution: 105 OK (95 pre-fold + 10 new) -> focused-postfold.txt.
- full suite `PYTHONPATH=. python3 -m unittest discover -s factory -p 'test_*.py'`: 219 OK (209 pre-fold + 10 new reject-case; unchanged baseline) -> full-regression-postfold.txt.
- end-to-end verifier-2-review/v2-integration/probe_v2_e2e.py: all OK, ALL-E2E-OK (internal-bl-leaf/nested, mem roundtrip, reloc-section-relative-branch green with fixed helpers) -> e2e-output-postfold.txt.
- compiled-guest baselines kept green: fresh `clang -target arm64-apple-ios17.0 -O1` compile of `host_add(19,23)` fixture -> execute_object 42; direct return 73 -> 73 -> baselines-postfold-fresh.txt (pre-fold reproduction identical 42/73).

## Fail-closed helper contract carried (F1-F4), tests not weakened

Accepted 444c595 reject-case tests green post-fold cover the bead contract: F1 negative aligned relocation offset (-4/-8/-4096) and section-relative negative rejected ValueError before resolving (SiteWindowFailClosedTests.test_negative_aligned_offset_rejected / test_negative_offset_section_relative_rejected); F2 offset at/past section end (64/68/4096/1<<20) rejected ValueError fail-closed while last-instruction site offset=60 still accepted (test_offset_at_section_end_rejected / test_offset_past_section_end_rejected / test_last_instruction_site_still_accepted); F3 branch_link out-of-range return_at (-1/-5/-(1<<63)/1<<64/(1<<64)+7/1<<70) ValueError before assignment with reg30 untouched (assertEqual(regs[30],0) after rejects) while boundaries 0 / 2**64-1 / 0x1004 accepted (BranchLinkRangeFailClosedTests.test_out_of_range_return_address_rejected / test_boundary_values_accepted); F4 save_link/restore_link short registers ValueError before consuming/saving - rejected save leaves LinkSave unconsumed (len 1 preserved), rejected restore leaves saved 99 intact and restore-31 afterwards returns reg30=99 (RegisterGuardFailClosedTests.test_save_link_short_registers_fail_closed_without_saving / test_restore_link_short_registers_fail_closed_before_consuming / test_full_register_sequences_still_round_trip).

Detection preserved pre-fold (helpers were unfixed in the engine candidate): same accepted test file against pre-fold engine helpers d69b9c6:runtime/arm64_calls.py in scratch root /tmp/opencode/vf-r3-pre -> FAILED failures=5 errors=2 mapping exactly the F1-F4 rejects (SiteWindowFailClosedTests 4 FAILs, BranchLinkRangeFailClosedTests out-of-range FAIL, RegisterGuardFailClosedTests save/restore ERRORs) while boundary/last-instruction/round-trip guards pass pre-fold -> rejectcase-prefold-mapping.txt. Post-fold all 50 OK. Tests unmodified from accepted 444c595 version; nothing weakened, acceptance unchanged.

## Battery against folded candidate

- Unadapted battery verifier-2-review/v2-malformed-input/probe_v2_malformed.py against the folded worktree crashes at probe line 171 `branch_link(regsb2, -5)` -> ValueError invalid return address raised at runtime/arm64_calls.py line 180 -> battery-unadapted-crash-postfold.txt: proves the F3 fix raises exactly at the gap observation line inside the folded candidate; identical shape to pc-q7v scratch evidence battery-unadapted-crash-prefixfix.txt modulo probe path/root path only.
- Adapted battery (only the two sanctioned observation-line adaptations from pc-q7v: restore_link short-registers any-exception recording gains ValueError PASS; unguarded return_at=-5 NOTE becomes try/except ValueError PASS), copy committed as verifier-2-review/v3-fold/probe_v2_malformed_e5fixed_v3fold.py pointing at the folded worktree root; diff vs accepted adapted copy v2-e5-fix-review/probe_v2_malformed_e5fixed_adapted.py is the root sys.path line only. Run -> TOTAL 361 NONPASS 0 -> battery-adapted-v3fold.txt. Adaptations already proven non-weakening against pre-fix helpers in pc-q7v (still NONPASS 6 there).

## Engine guards and unsupported behavior (unchanged)

runtime/object_execution.py untouched: engine pre-resolve relocation-site guard ("relocation site outside text" ValueError before resolve_relocation) and full-length register sequences remain; helper-level fail-closed now double-covers with consistent ValueError fail-closed, no valid-path behavior change (e2e/baselines/suite green). Unsupported items recorded pc-q7v (immutable tuple full-length register sequences TypeError on restore_link/branch_link, save_link read-only succeeds) are byte-identical before/after the fold because the swap is the accepted 444c595 helper exactly; outside F1-F4 scope, reported unsupported, not silently passing.

## Verdict (fold execution only)

Fold candidate ready at exact tree; independent review requested through native beads (sling to verifier-1) at this commit; implementer does not claim verification of own implementation.

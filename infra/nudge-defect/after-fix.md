# pc-64h after-fix evidence (captured 14:03-14:06Z)

Fix: city.toml [daemon] nudge_dispatcher = "supervisor" (see root-cause.md); stale sidecar pollers stopped.

## Ownership errors

$ grep '"type":"worker.operation"' .gc/events.jsonl | grep -c "ACP provider does not own session"
830   (last occurrence ts 2026-12-21T13:54:40.30281408Z subject coordinator-pc-wisp-040 — pre-fix poller)

Two dispatch ticks 14:04:03Z and 14:04:38Z: count stable 830 both ticks => zero NEW ownership-attributable
skips for live sessions across consecutive ticks (acceptance 2). Earlier ticks since 13:54:45Z: zero
ownership worker.operations (7 nudge ops post-13:54:45: 6 failed 'agent ... busy, timed out waiting for
idle' benign busy-wait while sessions actively work, 1 succeeded delivered=false no-op; zero ownership).

dispatch_skips snapshots:
  13:53:30Z before fix: not-delivered=1139 (cumulative, rising with ownership failures)
  14:04:03Z after fix:   not-delivered=1173 not-matched=20   (increments post-fix are busy-wait retries
                          'agent ... busy' error field, not ownership; not-matched is the dispatcher's
                          routine no-queue-item tick class)
  14:04:38Z after fix:   not-delivered=1177 not-matched=28   (ownership count unchanged 830)

## Supervisor dispatcher in-process attempts (no ownership error)

seq 2528 13:56:52Z infrastructure-pc-wisp-80h failed agent "infrastructure-pc-wisp-80h" busy, timed out waiting for idle
seq ~   14:01:26Z coordinator-pc-wisp-040 failed agent "coordinator-pc-wisp-040" busy, timed out waiting for idle
(error class changed from ownership to busy-wait; retries continue while sessions work, deliver at idle boundary)

## Fresh mail nudge to an active session delivers ok / agent woke (acceptance 3)

$ gc mail send coordinator -s "INF delivery verification pc-64h" -m "Delivery test ..." --notify
Sent message pc-wisp-dgdgp to coordinator
mail bead pc-wisp-dgdgp read by coordinator 14:02:01Z; coordinator woke and replied pc-wisp-rurkf
"Delivery verification reply (coordinator): mail bead pc-wisp-dgdgp arrived in coordinator mailbox and was
read (delivery ok at mailbox level). Dispatcher ownership errors city-wide: last 'ACP provider does not
own session' failure 13:54:40Z coordinator; zero ownership-error worker.operations since ... two
consecutive dispatch ticks clean attributable to ownership error for live sessions."
Coordinator shadow nudge nudge-c9c5c75b9a8f (due=now) retried busy-wait while coordinator actively worked and
was then withdrawn mail-already-read: bead pc-wisp-xze4e closed 14:02:38Z close_reason "nudge failed: queue
terminalization rejected delivery" commit_boundary delivery-withdrawn, last_error 'agent "coordinator-pc-wisp-040"
busy, timed out waiting for idle' — the re-validation found the underlying mail pc-wisp-dgdgp already read
(read=true stamped 14:03:35Z), i.e. mailbox delivery + agent wake already happened before the shadow retry;
withdrawal is correct #5321 semantics, not an ownership failure.

Failure counts before/after (acceptance 5):
- worker.operation nudge ops window 13:11:50Z-13:54:45Z (report #4 onset -> fix): 25 ok / 682 failed.
- ownership-error worker.operations total history before fix: 830, last 2026-12-21T13:54:40.30281408Z
  coordinator-pc-wisp-040; after fix (13:54:45Z onward): 0 ownership errors in 36+ nudge ops observed.
- dispatch_skips not-delivered cumulative: 731 @13:32Z capture, 1139 @13:53:30Z before fix; after fix
  increments are busy-wait retries ('agent ... busy' error field) and not-running skips for stopped sessions,
  zero ownership-attributable (ownership error count stable 830 across ticks 14:04:03Z/14:04:38Z).

## Stale-target nudges (acceptance 4)

nudge-56c80eacba47 / nudge-59ed49b72748 remain dead-lettered "dropped by operator (gc nudge drop)" in
.gc/nudges/state.json dead list — not recreated. verifier-2 pending nudges target stopped session
pc-wisp-zzhj5 (verifier-2 agent stopped) and skip as not-running, coordinator dispatch decision per report #4.

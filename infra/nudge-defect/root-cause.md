# pc-64h root cause: nudge delivery ownership defect (ANOMALY B)

Date: 2026-12-21. Infrastructure role, worktree work-infrastructure.
Harness: gc 1.5.3 build 586ec41cd57f17de6108a925c30deb3ca81d5366 (Gas City, MIT; source read read-only at
/tmp/opencode/gascity for diagnosis only, no proprietary code copied).

## Observed failure (before fix)

worker.operation nudge ops failed city-wide with:

    session not found: ACP provider does not own session "<session_name>"

e.g. session_name verifier-2-pc-wisp-zzhj5 / coordinator-pc-wisp-040, provider pocketgrid-opencode,
delivered=false, result=failed. 830 ownership-error worker.operations in .gc/events.jsonl before the fix
(last at 2026-12-21T13:54:40Z coordinator-pc-wisp-040). dispatch-tick skips not-delivered cumulative rose
731 (13:32Z capture) -> 1139 (13:53:30Z) -> 1155+ while failing. Live sessions verifier-2 held 3 due=now
nudges failing into in-flight leases; nudge-051c58a21a4d terminalized rejected delivery earlier per report #4.

## Mechanism (harness code, read-only diagnosis)

1. ACP session/prompt delivery requires the process that owns the in-memory ACP connection:
   internal/runtime/acp/acp.go Provider.Nudge(name) -> p.conns[name] missing returns
   fmt.Errorf("%w: ACP provider does not own session %q", runtime.ErrSessionNotFound, name).
   Only the supervisor process (PID 3632, `gc supervisor run`) spawns `opencode acp` children
   (PPID 3632) and owns conns keyed by runtime session name "<agent>-<session-id>"
   (control sockets /run/user/1001/gc/acp/856a89da/s*.name contain e.g. verifier-2-pc-wisp-zzhj5).
2. City config had [session] provider="acp" (all PocketGrid agents are opencode-family -> ACP transport)
   and daemon.nudge_dispatcher unset => legacy mode: cmd/gc/cmd_nudge.go maybeStartNudgePoller spawns a
   per-session sidecar `gc nudge poll --city ... --session <session_name> <session_id>`. That sidecar can
   observe the control socket but cannot deliver prompts: every delivery attempt returns the ownership
   error above (queuedNudgeReleaseAfter releases claims immediately on ErrSessionNotFound, so the poller
   retries forever: worker.operation failures every ~2-5s per session, not-delivered skips rising).
3. The intended guard `if target.sessionTransport() == "acp" { return }` in maybeStartNudgePoller is
   bypassed for these sessions because nudgeTarget.sessionTransport() resolves t.transport (raw session
   bead transport metadata, empty for pocketgrid-opencode sessions) or t.agent.Session (empty); the
   resolved family opencode->acp is not consulted on this path. Spawn paths: gc prime --hook SessionStart
   hook (cmd/gc/cmd_prime.go:425 builds nudgeTarget without transport), mail/sling enqueue paths.
   Legacy mode also leaves warm-idle ACP delivery to hook-drain only (code comment cmd/gc/cmd_nudge.go:2034:
   "configure daemon.nudge_dispatcher = \"supervisor\" for dispatcher-owned queued delivery"), and a
   warm-idle ACP session never fires its hooks on its own (cmd/gc/nudge_dispatcher.go), so queued nudges
   piled up undelivered city-wide.
4. Supervisor-hosted dispatcher (daemon.nudge_dispatcher = "supervisor") runs delivery inside the city
   runtime process that owns the ACP connections, so the dispatcher session_name lookup resolves to an
   owned session: cmd/gc/city_runtime.go nudgeDispatchTick -> dispatchAllQueuedNudges -> tryDeliverQueuedNudgesByPoller
   with cr.sp; wake-socket fast path on enqueue (internal/nudgequeue WakeSocketPath) plus patrol-tick
   fallback every patrol interval (default 30s). maybeStartNudgePoller returns early in supervisor mode,
   so no sidecar pollers race the dispatcher.

## Fix applied

City config /home/runner/work/_temp/pocketgrid-city/city.toml (harness city config, reachable config; not a
factory policy/workflow/reference fixture):

    before: [beads] provider="bd" / [session] provider="acp"   (no [daemon] section)
    after:  added
           [daemon]
           nudge_dispatcher = "supervisor"

`gc config show` resolves [daemon] nudge_dispatcher = "supervisor"; `gc reload` reported the controller
already re-read effective config (revision b611be369b001019bf5ca2962420cdc5316e77baaed641f7f5151784b56c9bb,
outcome no_change on repeat). Effective immediately: supervisor dispatcher ticks observed (dispatch-skips
not-matched class appears, nudge claims in-flight from supervisor-side attempts with in-process errors).

Stale sidecar pollers stopped after the switch so they cannot race the dispatcher (they were the only
ownership-error emitters left): coordinator poller PID 288707 SIGTERM ~13:54:50Z after cmdline match
(`gc nudge poll --city /home/runner/work/_temp/pocketgrid-city --session coordinator-pc-wisp-040 pc-wisp-040`);
engineer-3 poller PID 564394 had already exited with its drained session. pgrep "gc nudge poll" empty after.
No new pollers spawn in supervisor mode (maybeStartNudgePoller early-return; wait-nudge poller path is
codex/pi-family only).

Session-id routing alternative not needed: supervisor-mode dispatcher resolves session_name to the
supervisor-owned connection in-process; the poller-side fallback (workerHandleForNudgeTarget sessionID
handle) cannot help a sidecar whose provider instance owns no connections at all.

## After fix (evidence in after-fix.md)

- Zero worker.operation ownership errors since 13:54:40Z (count stable 830 across ticks).
- Supervisor dispatcher attempts in-process: seq 2528 13:56:52Z infrastructure-pc-wisp-80h failed
  'agent "infrastructure-pc-wisp-80h" busy, timed out waiting for idle' (busy-wait, NOT ownership) while my
  session actively worked; same class for coordinator 14:01:26Z.
- Fresh mail nudge to active session coordinator delivered: mail bead pc-wisp-dgdgp read by coordinator
  14:02:01Z, coordinator woke and replied pc-wisp-rurkf (delivery ok at mailbox level per coordinator).
- Acceptance-item notes and handoff in bead pc-64h notes and mail to coordinator.

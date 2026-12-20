# Native reference corpus

These JSON files contain observations of original PocketGrid probes executed against public Apple APIs, not Apple implementation code.

- uikit.json: run [50606428232](https://github.com/en0ma/PocketGrid/actions/runs/50606428232), job 156152658637. Native capture succeeded; the original differential test exposed the alpha boundary discrepancy.
- scroll.json: run [50606956130](https://github.com/en0ma/PocketGrid/actions/runs/50606956130), job 156154333035. Native capture and existing differential tests succeeded.

Both files were transcribed from actual job logs. They are not exhaustive specifications.

## Promotion policy

1. Record probe source commit, runner image, Xcode and simulator runtime, job ID and observation digest for new captures.
2. Preserve raw native output separately from implementation predictions.
3. Review new or changed observations independently before updating the committed reference.
4. Never replace an expected value solely to make a runtime test pass.
5. Keep platform-version differences as separate fixtures rather than silently overwriting older observations.
6. Treat absent or failed observations as unverified, not passing.

Linux verification consumes the committed reference; macOS is required only for new observations or deliberate refreshes. The historical fixtures above predate the complete provenance policy and lack some metadata.

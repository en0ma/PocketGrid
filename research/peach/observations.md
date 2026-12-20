# Prior browser investigation — historical notes, not raw capture
Observed on public Peach demo: simulator iframe, separate shell/compositor/native process/thread workers, shared memory and Atomics, Graphite/headless WASM assets. Earlier capture recorded 699 responses, 85 WASM files, 76 validated modules; raw files are not presently in this repository.
## ABI and linker
Observed custom sections peach.native-image-v1, peach.sdk-thunks, peach.lazy-code-v2, peach.lazy-dyld-v1, peach.lazy-data-v1, peach.dyld-table-v1. Two inspected SDK modules declared 3100 and 252 initial memory pages and table minima 360328 and 538699. First nested thunk module had 6529 numeric SDK imports and exports. Lazy-code tables had 277 and 120 entries respectively, approximately 97 MB combined declared sizes before deduplication. Inferred lazy dispatch and symbol packs; exact compiler/linker implementation unverified.
## Workers and rendering
Observed native process/thread/lazy-fetch/JSI workers, futex messages, Atomics waits, shared memory, compositor and shell workers, scene ring ports, native surface and Metal bridge names. Inferred retained scene/surface composition; GPU API availability alone does not prove GPU execution.
## Compilation
Observed artifact loaders and metadata validation, cache name peach-native-artifacts-v1, SDK binding pairs and startup/interaction parts. No compiler endpoint verified. Public documentation describes source recompilation rather than booting iOS.
## Sources
https://peachsim.com/why
https://peachsim.com/docs/peach/architecture
https://peachsim.com/docs/peach/ios
https://peachsim.com/docs/peach/architecture/proof
Vendor claims are not independent measurements. Recollect raw evidence using authorized public browser observation; do not copy proprietary implementation.

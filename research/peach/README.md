# Peach research synthesis

Sources: https://peachsim.com/why ; https://peachsim.com/docs/peach/architecture ; https://peachsim.com/docs/peach/platforms ; https://peachsim.com/docs/peach/ios ; https://peachsim.com/docs/peach/architecture/proof .

Prior browser observations: simulator iframe, separate shell/compositor/native process and thread workers, WASM modules, shared memory/Atomics, Graphite and headless assets. Observed custom sections peach.native-image-v1, peach.sdk-thunks, peach.lazy-code-v2, peach.lazy-dyld-v1; inferred lazy function dispatch and symbol packs. SDK replacement rather than booting iOS; vendor reports Swift/ObjC compilation, memory64, Skia Graphite, WebGPU and native backends. Vendor performance/coverage claims are not independently audited. GPU exposure is not proof of acceleration. Compiler internals, arbitrary IPA execution and complete ABI remain unverified. No proprietary bundles or source included.

Independent approach: public API signatures, black-box behavioral probes, clean-room implementations, differential testing. Prior owned ARM64 object compiled with clang; external BR26 relocation observed, iOS executable linking failed on local lld. Execution not demonstrated. Explore LLVM, Unicorn, Wasmtime, Skia, Yoga, Swift Foundation; review licenses before adoption.

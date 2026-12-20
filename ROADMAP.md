# PocketGrid product roadmap

Independent source-compatible mobile runtime, experimental authorized ARM64 binary execution, and agent-native virtual devices. Infrastructure commissioning is tracked separately in factory/infrastructure-backlog.json.

- **PG-01** Automated Peach observation and evidence index — dependencies: none
- **PG-02** Apple public API inventory — dependencies: none
- **PG-03** Native behavioral conformance laboratory — dependencies: none
- **PG-04** Portable runtime host ABI — dependencies: none
- **PG-05** Swift and Objective-C source compilation — dependencies: PG-04
- **PG-06** ARM64 Mach-O execution — dependencies: PG-04
- **PG-07** Dynamic linker and lazy loading — dependencies: PG-05, PG-06
- **PG-08** Objective-C runtime and Swift ABI — dependencies: PG-06
- **PG-09** Foundation and host services — dependencies: PG-04
- **PG-10** CoreGraphics and QuartzCore — dependencies: PG-03, PG-04
- **PG-11** Scene graph and compositor — dependencies: PG-10
- **PG-12** UIKit compatibility — dependencies: PG-02, PG-03, PG-09, PG-10, PG-11
- **PG-13** SwiftUI compatibility — dependencies: PG-05, PG-12
- **PG-14** React Native and Expo compatibility — dependencies: PG-11, PG-12
- **PG-15** Application lifecycle and persistent storage — dependencies: PG-04, PG-09
- **PG-16** Authorized application execution — dependencies: PG-06, PG-08, PG-12, PG-15
- **PG-17** Virtual device sessions — dependencies: PG-04, PG-15
- **PG-18** Revision-aware semantic agent API — dependencies: PG-12, PG-17
- **PG-19** Remote display and streaming — dependencies: PG-11, PG-17
- **PG-20** Compatibility and performance evaluation — dependencies: PG-03, PG-16, PG-18, PG-19

Every task requires an evidence citation, reproducible acceptance test, independent verification and durable commit. Start with small owned fixtures; do not claim full iOS compatibility.

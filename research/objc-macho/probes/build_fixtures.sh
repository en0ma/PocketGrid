#!/usr/bin/env bash
# Reproduce owned fixtures exactly as recorded in research/objc-macho/recorded/.
# clang: Ubuntu clang version 18.1.3 (1ubuntu1); target arm64-apple-ios17.0.
set -e
cd "$(dirname "$0")/../fixtures"
mkdir -p bin
clang -target arm64-apple-ios17.0 -c answer.c -o answer.o
clang -target arm64-apple-ios17.0 -c entry.c -o entry.o
clang -target arm64-apple-ios17.0 -x objective-c -c greeter.m -o greeter.o
clang -target arm64-apple-ios17.0 -nostdlib -e _answer -fuse-ld=lld answer.o -o bin/ans_ns
clang -target arm64-apple-ios17.0 -nostdlib -e _answer -fuse-ld=lld -Wl,-fixup_chains answer.o -o bin/ans_fc
echo "fixtures rebuilt"

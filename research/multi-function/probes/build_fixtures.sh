#!/usr/bin/env bash
# Reproduce the owned multi-function fixture exactly as recorded in
# research/multi-function/recorded/. clang: Ubuntu clang version 18.1.3 (1ubuntu1);
# target arm64-apple-ios17.0 everywhere (see ../README.md environment block).
set -e
cd "$(dirname "$0")/../fixtures"
clang -target arm64-apple-ios17.0 -O1 -c multi.c -o multi.o
echo "fixtures rebuilt"

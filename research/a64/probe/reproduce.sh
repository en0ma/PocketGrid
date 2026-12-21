#!/bin/bash
# research-1 owned probe: raw capture generator for research/a64 compiler-generated examples.
# Writes pure tool output (llvm-objdump -d, then -r) per fixture per optimization level.
# Reproduce commands are recorded in research/a64/*.md; this script is the single entry point.
set -u
HERE="$(cd "$(dirname "$0")/.." && pwd)"   # research/a64
FIX="$HERE/fixtures"
CAP="$HERE/captures"
mkdir -p "$CAP"
CLANG=${CLANG:-clang}
OBJDUMP=${OBJDUMP:-llvm-objdump-18}
TARGET=arm64-apple-ios17.0
rc=0
for opt in O0 O1; do
  for f in arith logic stack call; do
    src="$FIX/$f.c"
    obj="/tmp/a64res-$f-$opt.o"
    if ! "$CLANG" -target "$TARGET" -$opt -c "$src" -o "$obj"; then
      echo "FAIL compile $f $opt" >&2; rc=1; continue
    fi
    { "$OBJDUMP" -d "$obj"; echo; "$OBJDUMP" -r "$obj"; } > "$CAP/$f-$opt.txt"
  done
done
exit $rc

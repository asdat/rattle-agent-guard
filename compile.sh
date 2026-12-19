#!/bin/sh
set -eu
mkdir -p build
sed '/^#\[total\]$/d; /^    ensures .*}$/d' guard/src/lib.rt > build/guard.rs
rustc --edition 2024 --crate-type lib -C overflow-checks=yes --emit mir build/guard.rs -o build/guard.mir

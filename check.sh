#!/bin/sh
set -eu
cd "$(dirname "$0")"
./compile.sh
"${PYTHON:-python3}" proof/verify.py
rustc --edition 2024 -C overflow-checks=yes replay.rs -o build/replay
build/replay 100 3 5 < tests/session.txt > build/session.out
diff -u tests/session.expected build/session.out
echo "Replay fixture passed"
"${PYTHON:-python3}" tests/mutations.py

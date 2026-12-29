#!/usr/bin/env bash
#
# dockerfile-parse/mayhem/build.sh — compile the ELF launchers for the Atheris harnesses and the pytest
# oracle runner.
#
# dockerfile-parse is a pure-Python Dockerfile parser with no dependencies and no native code. Its harnesses
# (mayhem/harnesses/fuzz_*.py) run under Atheris (libFuzzer) and import the library straight from
# this source tree (the launcher puts /mayhem on PYTHONPATH), so nothing is installed or compiled
# for the library itself and a PATCH to /mayhem/dockerfile_parse takes effect on the next run. The only
# Python dependency, atheris, is installed into the image's system Python by the Dockerfile (root +
# network); this script never touches the network, so its re-run (non-root, --network none) is
# idempotent and air-gapped: it only recompiles the launchers with clang.
#
# Mayhem needs every target cmd: to be an ELF, hence one tiny C launcher per entry point.
set -euo pipefail

# clang rejects SOURCE_DATE_EPOCH='' — must be unset or a valid integer.
[ -n "${SOURCE_DATE_EPOCH:-}" ] || unset SOURCE_DATE_EPOCH

SRC="${SRC:-/mayhem}"
cd "$SRC"

: "${CC:=clang}"
# DWARF <= 3 (SPEC 6.2 item 10): clang-19's plain -g emits DWARF-5, which Mayhem's triage can't read.
: "${DEBUG_FLAGS:=-g -gdwarf-3}"

# The fuzzed code is pure Python, instrumented at runtime by Atheris; the launchers are exec()
# wrappers, so the sanitizer flags are not applied to them (they would only instrument the wrapper).
echo "SANITIZER_FLAGS=${SANITIZER_FLAGS-<unset>} (pure-Python target; not applied to the exec launchers)"
echo "DEBUG_FLAGS=$DEBUG_FLAGS"

build_launcher() {
  local out="$1" script="$2"
  [ -f "$script" ] || { echo "missing $script" >&2; exit 1; }
  echo "--- $SRC/$out -> $script"
  "$CC" $DEBUG_FLAGS -O1 -DPY_SCRIPT="\"$script\"" -DSRC_ROOT="\"$SRC\"" -o "$SRC/$out.tmp" mayhem/launcher.c
  mv -f "$SRC/$out.tmp" "$SRC/$out"
}

for h in mayhem/harnesses/fuzz_*.py; do
  name="$(basename "$h" .py)"
  build_launcher "${name//_/-}" "$SRC/$h"
done

# Oracle runner: dockerfile-parse's own pytest suite, run through an ELF so the sabotage check can neuter it.
build_launcher dockerfile-parse-tests "$SRC/mayhem/run_tests.py"

echo "build.sh complete:"
ls -la "$SRC"/fuzz-* "$SRC/dockerfile-parse-tests"

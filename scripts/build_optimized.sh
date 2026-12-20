#!/bin/bash
# Builds a compiler from unchanged C sources, with a gcc optimization level added.
# Usage: RISCV_GCC=... TOOL=... scripts/build_optimized.sh SOURCE_FOLDER LEVEL OUTPUT_FOLDER
# Example: scripts/build_optimized.sh replication/guest O2 guest_O2
set -eo pipefail
A=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$3/out/platform"
cp "$1"/*.c "$1"/*.h "$1"/*.ld "$3/"; cp "$1/out/platform/platform.h" "$3/out/platform/"
# The replication's build script takes the C compiler as a parameter: give it one that adds the option.
W=$(mktemp); trap 'rm -f "$W"' EXIT
printf '#!/bin/sh\nexec "%s" -%s "$@"\n' "$RISCV_GCC" "$2" > "$W"; chmod +x "$W"
RISCV_GCC=$W bash "$A/replication/scripts/build_guest.sh" "$3"

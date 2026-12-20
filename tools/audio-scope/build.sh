#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
LC_ALL=C "${CC_WASM:-clang}" --target=wasm32-unknown-unknown -std=c11 \
  -Wall -Wextra -Werror -O2 -ffreestanding -fno-builtin -fno-math-errno -nostdlib \
  -Wl,--no-entry -Wl,--strip-all -Wl,--export-memory \
  -Wl,--export=frame_size -Wl,--export=samples -Wl,--export=magnitudes \
  -Wl,--export=results -Wl,--export=analyze analyzer.c -o analyzer.wasm

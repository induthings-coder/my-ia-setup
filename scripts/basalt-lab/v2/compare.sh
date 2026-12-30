#!/bin/bash
# Run in a CPU-only container with the prepared trees mounted read-only under /lab.
set -euo pipefail
cd /tmp
flags=(-DBASALT_CUDA_CC=120 -O3 -DNDEBUG -std=c++20 -Wall -Wextra -mavx2 -mfma -mf16c -mno-avx512f)
for v in stock avx2; do
  c++ "${flags[@]}" -I/lab/$v/include -Dcpu=cpu_$v -ffunction-sections -c /lab/$v/src/kernels/cpu/mxfp4_avx2.cpp -o "$v.o"
done
c++ "${flags[@]}" /lab/compare.cpp stock.o avx2.o -Wl,--gc-sections -o probe
./probe

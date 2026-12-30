#pragma once
#include <cstdint>
#include <cstdio>
#include <cstdlib>

// Diagnostic image only. One process and one writer per fresh /data.
inline bool coder_trace(int layers, int k, int rows, size_t stride,
                        const int32_t* ids, const uint8_t* kept, bool verify) {
    if (!std::getenv("BASALT_CODER_TRACE")) return true;
    static FILE* out = std::fopen("/data/windows.txt", "wx");
    if (!out) return false;
    std::fprintf(out, "%d %d %d", verify, rows, k);
    for (int r = 0; r < rows; ++r) std::fprintf(out, " %d", kept[r]);
    for (int l = 0; l < layers; ++l)
        for (int i = 0; i < rows * k; ++i)
            std::fprintf(out, " %d", ids[l * stride + i]);
    std::fputc('\n', out);
    return std::fflush(out) == 0 && !std::ferror(out);
}

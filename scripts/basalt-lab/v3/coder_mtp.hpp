#pragma once
#include <cstdlib>

namespace basalt::program::serve::coder_mtp {
inline bool enabled() {
    static const bool active = [] {
        const char* p = std::getenv("BASALT_CODER_MTP");
        return p && p[0] == '1' && p[1] == '\0';
    }();
    return active;
}

// The verifier just used two of three available drafts. If the reduced launch
// again yields width three, available == 2 restores the original launch size.
constexpr int plan(int wanted, int width, int available, int neural, bool eligible, bool active) {
    return active && eligible && wanted == 3 && width == 3 && available == 3 && neural == 2
        ? 2 : wanted;
}
}  // namespace basalt::program::serve::coder_mtp

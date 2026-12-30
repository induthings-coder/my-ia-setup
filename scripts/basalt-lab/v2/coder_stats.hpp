#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstdint>

namespace basalt::models::mistral5 {
inline bool coder_enabled() {
    const char* p = std::getenv("BASALT_CODER_STATS");
    return p && p[0]=='1' && p[1]==0;
}

// One producer per data set. Read only after stream synchronization or thread join.
struct CoderCpu {
    bool enabled = coder_enabled();
    uint64_t jobs[29][9]{}, visits[29]{};
    void save() const {
        if (!enabled) return;
        auto f = std::fopen("/data/cpu_jobs.csv", "wx");
        if (!f) { std::perror("cpu_jobs"); return; }
        std::fprintf(f,"layer,visits,nt1,nt2,nt3,nt4,nt5,nt6,nt7,nt8\n");
        for (int l=0;l<29;++l) {
            std::fprintf(f,"%d,%llu",l,(unsigned long long)visits[l]);
            for (int t=1;t<=8;++t) std::fprintf(f,",%llu",(unsigned long long)jobs[l][t]);
            std::fputc('\n',f);
        }
        if (std::fclose(f)) std::perror("cpu_jobs");
    }
};

struct CoderMtp {
    int32_t* ids = nullptr;
    uint64_t hist[3][512]{};
    bool record(int n, int k) {
        if (n<1 || n>3 || k!=10 || !ids) return false;
        for (int j=0;j<n;++j) {
            for (int i=0;i<k;++i) {
                int e = ids[j*k+i];
                if (e<0 || e>=512) return false;
                for (int h=0;h<i;++h) if (ids[j*k+h]==e) return false;
            }
        }
        for (int j=0;j<n;++j)
            for (int i=0;i<k;++i) ++hist[j][ids[j*k+i]];
        return true;
    }
    void save() const {
        if (!ids) return;
        auto f=std::fopen("/data/mtp.csv","wx");
        if (!f) { std::perror("mtp"); return; }
        std::fprintf(f,"expert,step1,step2,step3\n");
        for (int e=0;e<512;++e)
            std::fprintf(f,"%d,%llu,%llu,%llu\n",e,(unsigned long long)hist[0][e],
                         (unsigned long long)hist[1][e],(unsigned long long)hist[2][e]);
        if (std::fclose(f)) std::perror("mtp");
    }
};
}

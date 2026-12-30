"""Instrument a new copy of pinned sources, never the deployed tree."""
from pathlib import Path
import shutil
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
tree = root / 'diag'
shutil.copytree(root / 'stock',tree)
model = tree / 'src/models/mistral5'
shutil.copyfile(here/'coder_stats.hpp', model/'coder_stats.hpp')
shutil.copyfile(here/'Dockerfile.v2',tree/'Dockerfile.v2')


def edit(path, old, new):
    text = path.read_text()
    if text.count(old)!=1:
        raise ValueError(old)
    path.write_text(text.replace(old,new))


for f in ('session_internal.hpp','experts.cpp'):
    path = model/f
    text = path.read_text()
    path.write_text('#include "models/mistral5/coder_stats.hpp"\n'+text)
edit(model/'experts.cpp','struct TierExperts::Impl {','''struct TierExperts::Impl {
    CoderCpu coder;''')
edit(model/'experts.cpp','        for (cudaEvent_t e : done_ev)','''        coder.save();
        for (cudaEvent_t e : done_ev)''')
edit(model/'experts.cpp','        if (std::string err; tier->visit_reads()', '''        if (coder.enabled && !peer_only && layer>=0 && layer<29) {
            static_assert(cpu::MAXT == 8);
            ++coder.visits[layer];
            for (int i=0;i<nj;++i) ++coder.jobs[layer][jobs[(size_t)i].nt];
        }
        if (std::string err; tier->visit_reads()''')
edit(model/'session_internal.hpp','struct Drafts {','''struct Drafts {
    CoderMtp coder;''')
edit(model/'session.cpp','        ds_.io_h = (int32_t*) h;', '''        if (coder_enabled()) {
            static_assert(kMaxDrafts == 3);
            void* buffer = nullptr;
            if (m_.slots()!=1 || g_.n_used!=10 || g_.n_expert!=512 || g_.n_moe!=28 ||
                cudaHostAlloc(&buffer, 30*sizeof(int32_t), cudaHostAllocDefault)!=cudaSuccess) {
                err = "coder-v2 needs one slot, Mistral Nano and pinned staging";
                return false;
            }
            pinned_.push_back(buffer);
            ds_.coder.ids = static_cast<int32_t*>(buffer);
        }
        ds_.io_h = (int32_t*) h;''')
edit(model/'session.cpp','    ds_.graphs.clear();','''    ds_.graphs.clear();
    ds_.coder.save();''')
edit(model/'session_mtp.cpp','        cudaEventRecord(join_ev_, side_);\n        bk::rms_norm_rows(ds_.x', '''        if (ds_.coder.ids) {
            const auto* ids = ring && m_.experts()->off_card() ? m_.experts()->choices(mt.moe.layer,1) : w.ids;
            if (cudaMemcpyAsync(ds_.coder.ids + j*10,ids,10*sizeof(int32_t),cudaMemcpyDeviceToHost,side_)!=cudaSuccess)
                throw std::runtime_error("coder-v2: MTP routes copy failed");
        }
        cudaEventRecord(join_ev_, side_);
        bk::rms_norm_rows(ds_.x''')
edit(model/'session_mtp.cpp','    n = std::min(ds_.pending, max_n);','''    if (ds_.coder.ids && !ds_.coder.record(ds_.pending,g_.n_used))
        return {model::Status::Error, "coder-v2 invalid MTP choices"};
    n = std::min(ds_.pending, max_n);''')
edit(tree/'src/program/serve/slot_window.cpp','    stats_window(b, T - 1, std::max(0, emit_a), emitted);','''    stats_window(b, T - 1, std::max(0, emit_a), emitted);
    static const bool trace = [] {
        const auto* v = std::getenv("BASALT_CODER_STATS");
        return v && v[0]=='1' && v[1]==0;
    }();
    if (trace) {
        static FILE* const file = std::fopen("/data/verify.txt","wx");
        if (!file) return failed("coder-v2 verify open failed");
        if (std::fprintf(file,"%d %d %d %d %d %d %d %d %d\\n",T,a,std::max(0,emit_a),emitted,
                         w.kept,int(w.from_sfx),int(w.from_grammar),w.n_neural,sl.n_dr_neural)<0 ||
            (fin && std::fflush(file))) return failed("coder-v2 verify write failed");
    }''')

"""Generate one fresh, opt-in MTP experiment. Never edits the deployed checkout."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def prepare(root):
    root = root.resolve()
    if root.is_relative_to((Path.home() / 'strata-poc').resolve()):
        raise ValueError('Usar una ruta de laboratorio fuera de strata-poc')
    subprocess.run([sys.executable, '-B', HERE.parent/'prepare.py', root], check=True)
    serve = root/'src/program/serve'
    path = serve/'slot_window.cpp'
    text = path.read_text()
    edits = [
        ('#include "batch_plan.hpp"', '#include "batch_plan.hpp"\n#include "coder_mtp.hpp"'),
        ('    sl.n_dr = 0;\n    sl.n_dr_neural = 0;\n    w.a = a;',
         '    const int available_neural = sl.n_dr_neural;\n    sl.n_dr = 0;\n    sl.n_dr_neural = 0;\n    w.a = a;'),
        ('    w.drafting = false;\n    return true;', r'''    // Keep all original stop, grammar, copy and launch-skip decisions.
    const auto& sampler = slot_sampling[(size_t) b];
    const bool eligible = lone_round && bs.size() == 1 && s.max_window() == 4 &&
        (sampler.greedy || sampler.temperature <= 0.0f) && !w.from_sfx && !w.from_grammar &&
        !w.cost_planned && !w.confident && w.tree_acc < 0 && !sl.script_guard.on &&
        !(sl.guard && sl.guard->on());
    const int original = w.want;
    w.want = coder_mtp::plan(original, T, available_neural, w.n_neural, eligible, coder_mtp::enabled());
    const auto& trace = basalt::core::diagnostic_names().draft_log;
    if (!trace.empty()) {
        static FILE* const file = basalt::platform::open_file_utf8(trace + ".steps", "wx");
        if (!file || std::fprintf(file, "%d %d %d %d %d %d %d\n", T, available_neural, w.n_neural,
                                  int(eligible), original, w.want, int(fin != nullptr)) < 0 ||
            (fin && std::fflush(file))) return failed("coder MTP diagnostic write failed");
    }
    w.drafting = false;
    return true;''')]
    for old, new in edits:
        if text.count(old) != 1:
            raise ValueError('La versión no coincide con la base del experimento')
        text = text.replace(old, new)
    path.write_text(text)
    shutil.copyfile(HERE/'coder_mtp.hpp', serve/'coder_mtp.hpp')
    shutil.copyfile(HERE/'Dockerfile.v3', root/'Dockerfile.v3')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('new_directory', type=Path)
    prepare(parser.parse_args().new_directory)

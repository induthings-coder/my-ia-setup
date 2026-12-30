"""Export a pinned source snapshot into a new directory. No build or launch."""
import argparse
from pathlib import Path
import shutil
import subprocess

REV = "09a63c28966a905ba28752d74fd99a7ce970c961"
src = Path.home() / "strata-poc/basalt/v0.12.0"
p = argparse.ArgumentParser()
p.add_argument("destination", type=Path)
p.add_argument("--trace", action="store_true")
args = p.parse_args()
root = args.destination.resolve()
if root.is_relative_to(src.resolve()):
    p.error("Destino dentro de Basalt")
root.mkdir(mode=0o700)
with subprocess.Popen(["git", "archive", REV], cwd=src, stdout=subprocess.PIPE) as archive:
    subprocess.run(["tar", "-xf", "-", "-C", root], stdin=archive.stdout, check=True)
    if archive.wait():
        raise RuntimeError("git archive")
model = root / "src/models/mistral5"


def edit(file, before, after):
    path = model / file
    data = path.read_text()
    if data.count(before) != 1:
        raise ValueError(before)
    path.write_text(data.replace(before, after))


shutil.copyfile(src / "Dockerfile.test", root / "Dockerfile.test")
if args.trace:
    shutil.copyfile(Path(__file__).with_name("trace.hpp"), model / "trace.hpp")
    edit("experts.cpp", '#include "models/mistral5/experts_learn.hpp"',
         '#include "models/mistral5/experts_learn.hpp"\n#include "models/mistral5/trace.hpp"')
    edit("experts.cpp", "int log_rows = 0;", "bool verify_log = false;\n    int log_rows = 0;")
    edit("experts.hpp", "void end_window(int rows, cudaStream_t stream);",
         "void end_window(int rows, cudaStream_t stream, bool verify = false);")
    edit("experts.cpp", "TierExperts::end_window(int rows, cudaStream_t stream)",
         "TierExperts::end_window(int rows, cudaStream_t stream, bool verify)")
    edit("experts.cpp", "p.log_rows = rows;", "p.verify_log = verify;\n    p.log_rows = rows;")
    edit("session_forward.cpp", "ex->end_window(rows, stream_);",
         "ex->end_window(rows, stream_, head > 0);")
    edit("experts.cpp", "const size_t stride = log_stride(log_rows);", """const size_t stride = log_stride(log_rows);
        if (!coder_trace(learn_layers, k, log_rows, stride, h_log, row_kept.data(), verify_log)) {
            err = "cannot write coder trace";
            return false;
        }""")
    edit("experts.cpp", "p.verify_log = verify;", """p.verify_log = verify;
    if (verify && std::getenv("BASALT_CODER_TRACE")) {
        static FILE* slots = std::fopen("/data/slots.txt", "wx");
        if (!slots) { p.fail("cannot write slot trace"); return; }
        for (int l = 0; l < p.n_layers; ++l) {
            int count = 0;
            for (int e = 0; e < p.n_expert; ++e)
                count += p.residency.on_card[l * p.n_expert + e] != 0;
            std::fprintf(slots, "%d%c", count, l+1 == p.n_layers ? '\\n' : ' ');
        }
        std::fflush(slots);
    }""")

recipe = Path(__file__).with_name("Dockerfile.incremental").read_text()
if not args.trace:
    recipe = recipe.replace("src/models/mistral5/trace*.hpp ", "")
(root / "Dockerfile.incremental").write_text(recipe)

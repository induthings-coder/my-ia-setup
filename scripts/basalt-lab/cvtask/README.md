# cvtask reference harness for Basalt 0.12.0 (lab)

Re-runs the historical cvtask relay (`~/strata-poc/bench/cc/run_cc.sh`, 2026-12-21: Opus plan v2, six steps, one fresh
`claude -p` per step, automatic gate, up to 3 tries, auto-compact 150000, output cap 32000) against a **lab** copy of
the engine on `127.0.0.1:18080`, so that the result can be compared with the 0.10.0 runs (49/49 in 33.6 and 36.9 min).
Context and decisions: [BASALT-OPTIMIZATION.md](../../../BASALT-OPTIMIZATION.md).

| File | Role | Needs GPU |
| --- | --- | --- |
| `run_cvtask.sh` | The relay. No Git: accepted phases are file checkpoints. Refuses an existing folder and port 8080. Every agent runs in bubblewrap | Only a running lab server |
| `window_cvtask.sh` | One authorised window: stop production, lab engine with an ephemeral key, relay, **always** restore and verify production, then grade and report on CPU | Yes, exclusive |
| `grade.sh` | 49 hidden cases, own tests, repo suite, scope check, differential fuzz and production geometry, each in a no-network sandbox on copies | No |
| `report.py` | `report.json` / `report.md`: numbers only (no prompts, code or keys) | No |
| `runstats.py`, `tsline.py` | Per agent run: tokens, peak context, compactions, model time vs tool time from line arrival times | No |
| `fwd.py` | Byte relay: the sandbox has no network; its only way out is a Unix socket to the lab port | No |
| `fakes.py`, `test_cvtask.py` | CPU tests with a fake lab server and a fake `claude` (no inference) | No |

## Isolation of the agents

`bwrap --unshare-all --clearenv`: own network namespace (only loopback; `fwd.py` relays one port to the lab server),
private `/tmp`, `/run`, `/home`. Mounted: `/usr` and `/etc` read-only, the Claude Code binary, the test runner's Python
env (read-only), the workspace and a fresh config folder per agent run. Not mounted: `~/strata-poc` (hidden tests,
reference, earlier runs), this repo, `~/.claude*`, `~/.ssh`, the production key, the run's own `base/`, `logs/` and
`ckpt/`. Environment: only what Claude Code needs; no `ANTHROPIC_API_KEY`, so no paid fallback. The lab key is in the
agent's environment (Claude Code needs it); it only opens the lab server and is wiped when the window ends.

## Phase 4A · Coordinator checks (31 December 2026)

The coordinator invokes pytest directly through [validation.sh](validation.sh). It never executes the editable
`./t` on the host. The agent can still invoke it in its own sandbox. Collection, core tests and data tests run
in separate Bubblewrap namespaces with cleared environment, private /tmp, no relay socket or GPU and read-only
workspace and Python environment. Only the data run loads `test_canvas_determinism.py` and `test_mvtec_io.py`
with `/data/vis-sandbox/datasets/{mvtec_ad,mvtec_ad2}` mounted read-only. The other test runs see neither dataset.
The grader alone sees the private fixtures in its respective hidden and differential processes. Each graded pytest
process gets one writable JUnit file. The application cannot modify the grading copy between pytest invocations.

Both the relay and window check the dataset directories up front. The full grader requires them too. Use
`SUITE=0` only for partial CPU tests. Treat missing reports, any failed stage, open work, missing cases and unexpected
skips as incomplete validation. The grader's exit code alone is insufficient. Verify the per-stage codes in grade.json.

[scope.py](scope.py) compares SHA-256 per path across locales and rejects links and special files. Out-of-scope
edits block the data check and fail the automatic gate. The grader refuses such a workspace. The agent still
receives a limited diagnostic for core failures. No output from the MVTec tests goes into retry prompts.
The original six steps and up to three attempts are unchanged.

`logs/checks.tsv` records attempt, operation, start and end (epoch seconds) and exit status. report.py aggregates
calls, failures and seconds per operation across all attempts. The scope status reports whether manifest comparison
ran successfully. Actual violations are recorded in coord.tsv. Initial collection precedes the phase timer. Do not
add these measurements to phase duration. Collection after the gate is reused for logging. Retry feedback reuses
the failed output. These changes and the split pytest processes affect timing versus the original reference.

## Running

```bash
cd scripts/basalt-lab/cvtask
python3 -B -m unittest -v test_validation test_cvtask  # CPU only, fake agent and server, several minutes
DRY_RUN=1 bash window_cvtask.sh --authorised-gpu-window          # read-only preflight against live production
bash window_cvtask.sh --authorised-gpu-window                    # ONLY with a fresh, explicit authorisation
```

Run folders go to `~/basalt-cvtask-runs/<stamp>/` (`work/`, `base/` read-only, `ckpt/`, `logs/`, `grade/`) and
`<stamp>.window/` (engine log lines, memory samples, `window.json` with the restore checks). `base/` is read-only on
purpose: `chmod -R u+w` before deleting a run. `grade/` holds raw hidden-test and fuzz output: keep it private.

## Re-grade a completed run on CPU

For a local comparison, use a fresh private directory and the original read-only inputs. Keep raw reports and
generated source outside Git. Adjust the run timestamp for later experiments. This command includes the full fuzz
suite. It does not invoke Claude, contact the model or stop any service.

```bash
set -eu
umask 077
original="$HOME/basalt-cvtask-runs/20261231-063415"
scratch=$(mktemp -d)
mkdir "$scratch/logs"
cp -a "$original/work" "$original/run-id" "$scratch/"
cp "$original/logs/base.sha256" "$scratch/logs/"
nice -n 15 bash grade.sh "$scratch"
```

A resumed agent attempt keeps its interrupted stream and configuration. It uses a fresh suffix such as
`s2.1.resume1.jsonl`. Log readers should use coord.tsv to count completed attempts. The original workspace is
restored from the latest phase checkpoint before resuming.

## Phase 4B · paired export

Run from this directory after both supervisors have restored production and finished CPU grading.
This command works offline. It creates a new file and refuses to overwrite an existing report.

```bash
runs=~/basalt-cvtask-runs
python3 -B pair.py "$runs/20261231-075007" "$runs/20261231-083911" /tmp/cvtask-4b.json
```

The exporter checks the two source manifests, restoration flags, ephemeral key cleanup, memory samples,
grade and server totals. Only selected counters, timestamps in run IDs, categories and digests leave the
private folders. Keep streams, generated code and private evaluations out of version control.

- `complete` means the protocol reached the end with all phases closed. Check evaluation counters
  separately. A stopped run is graded on the working tree at interruption, which may contain edits
  beyond the latest checkpoint. A missing spread means that two complete runs were unavailable.
- `relay_s` includes startup of the coordinator and the first test collection. `relay_wall_s` goes
  from the first phase timer through the last phase. Only complete runs report that interval and
  aggregate client counters. `checks_s` includes both collections. CPU grading follows restoration.
- Server totals include cancelled generations. `decode_s` is reconstructed from printed token counts
  and rounded rates. `outside` counts logged requests outside saved phase spans, including interrupted
  work. An interrupted request may never emit a closing line. Client output and server totals can differ.
- `attempts` contains attempts with a coordinator record. `unfinished_streams` includes events for
  phases without a closing timestamp. API retries, server cancellations and gate rejections describe
  different levels and cannot be summed as unique failures.

Both 4B windows used commit `353d713`. After the two windows we fixed a timeout inherited from TCP
connection setup in `fwd.py`. The 10 s limit now applies only to connecting. Reproduce the regression
check with `python3 -B -m unittest -v test_fwd test_pair`. The local fake server pauses for 11 s before
each of two bytes. No production service or GPU is involved. Keep subsequent measurements separate.

## Phase 4C · transport

The coordinator passes a private append-only destination to the host side of fwd.py.
The relay records the first observed termination per connection, the direction being read,
the operation, errno, time from local TCP connection to first upstream read and maximum
interval between successful upstream reads (milliseconds). A send error concerns the
opposite endpoint. EOF indicates closure, not proof of success. This includes probes.
A process killed with open sockets may leave those connections unrecorded. No payloads
or HTTP headers are logged. The read intervals include scheduling and downstream writes.

Run the same pair.py command with two 4C folders. It reads logs/transport.ndjson and
reports the first saved step defining each public API. The latter is a text check, not
evidence of completeness. The VRAM attribution uses the Docker end timestamp minus
generated tokens divided by printed rate, then subtracts printed prefill time.
Samples outside or overlapping intervals remain unassigned. No causal inference or
measurement of desktop responsiveness is possible from these samples.

CPU checks from this folder on the host with Bubblewrap and local sockets available:

```bash
python3 -B -m unittest -v test_fwd test_pair test_transport \
  test_cvtask.Harness.test_global_timeout test_cvtask.Harness.test_timeout_leaves_phase_open
```

For the recorded 4C runs, after grading, run the following from this folder:

```bash
runs=~/basalt-cvtask-runs
python3 -B pair.py "$runs/20261231-094520" "$runs/20261231-101359" /tmp/cvtask-4c.json
for id in 20261231-083911 20261231-094520 20261231-101359; do
  bash review_probe.sh "$runs/$id"
done
```

The optional CPU probe uses Bubblewrap and a disposable copy. It reports a signed tile ID separately
from the basic API probes. Its output supplements code review. It does not award a score and is
never passed to the generator. Automatic scoring and the original benchmark remain unchanged.

## Series 4D

`CVTASK_4D=control` adds the signed `tile_idx` contract to the workspace SPEC. `CVTASK_4D=owners` adds the same contract
plus a per-step ownership note in the prompt. Unset keeps the earlier protocol. A resumed run must use the same value.

`series4d.sh` ran the four windows of 2026-12-31 (control, owners, owners, control). It expects a frozen copy of
`scripts/basalt-lab` in `~/basalt-cvtask-runs/harness-4d/` with a `harness.sha256`, waits while production is busy, and
stops on a failed restore, an engine or memory stop, or two hours of accumulated downtime. **It stops production: every
use needs a new authorisation.** Result: the contract works, the ownership note showed no benefit.

`review_probe.sh <run>` also runs `signed_oracle.py` (144 cases) on 4D runs. `profile_canvas.sh` and `compare_canvas.sh`
measure the slow canvas test on CPU, about 20 s and 60 s. `pair.py` takes one control and one owners run.

## Phase 4E · CPU review of 4D

On this host, with Bubblewrap available, from this directory:

```bash
runs=~/basalt-cvtask-runs
bash audit4e.sh "$runs"/20261231-{114339,124901,120245,122359}/work
nice -n 16 bash compare_gates.sh "$runs/20261231-114339"
```

The audit copies only vsx/ and the submitted test module into private temporary directories.
It checks 500 deterministic scenes per submission using scalar interpolation, the specified
SciPy smoothing, a coordinate set for provenance and a flood fill. It also checks input
preservation, Python output types and order reversal. Exit 0 for baseline means all own tests
pass. For a fault, 1 means pytest detected it and 0 means the fault survived. Mutations
reject negative IDs, omit smoothing from fuse_tiles, order x before y or round mean scores
through float32. These four faults are different from the earlier 16-fault study. For blinded
assessment, randomize copies outside the repository and keep the mapping from the reviewer.

compare_gates.sh runs the two actual suites in separate read-only namespaces on a finished
workspace. It compares all test names and rejects skips, errors and failures. The order is
serial, concurrent, concurrent, serial. No active relay calls this experiment. Keep the scope
check before any data access and keep the data mounts restricted to the data group.

## 4F · paquete para revisión independiente de 4D

```bash
python3 -IB blind4d.py ~/basalt-cvtask-runs/blind-4d-cpu-4f
```

El comando ya se ejecutó y requiere una ruta nueva para otra copia. Solo el subdirectorio
`review/` se destina a un revisor sin contexto previo. Su hermano private-map.json
permanece con el coordinador. No montar el resto del árbol, documentación de resultados,
pruebas privadas ni historial. El paquete contiene los archivos de implementación y
pruebas cotejados con el sexto punto de control, tiling.py de apoyo, contrato y criterios
B1–B5. Se neutralizaron la ruta del intérprete del contrato, una mención a la guía de
proyecto en el comentario de tiling.py y las marcas de modificación. No se modificaron
las soluciones ni se distribuyó el paquete. Anotar las deducciones del revisor antes
de revelar la correspondencia y combinar con las medidas externas.

## 4G · contraste de la revisión ciega

Después de registrar el dictamen independiente, se verificaron las tres hipótesis
técnicas sobre copias de solo lectura y sin red:

```bash
bash verify4g.sh ~/basalt-cvtask-runs/blind-4d-cpu-4f/review
```

Usar el paquete original. Una nueva exportación cambia el orden. Ver el [acta anterior
al cruce](../results/2026-12-31/revision-ciega-4g.md) y el diagnóstico de 4G en el
documento principal. Las sondas son posteriores a la evaluación original y no se
añadieron a la generación ni al conjunto de 49 casos.

## Plan original 4C y 4D · validación concurrente y long24

`run_cvtask.sh` ejecuta a la vez los grupos `core` y `data` de cada validación. Cada grupo conserva su salida, su código
y su fila en `checks.tsv`, y una interrupción termina ambos. Los tiempos de `checks.tsv` ahora se solapan, no se suman.

`TASK=long24` cambia la tarea a 24 pasos con una revisión cada 6 y un corrector si hay defectos (`task_long24.sh`). Las
indicaciones a los agentes son las de `run_cc.sh`. El grupo `data` se ejecuta solo al calificar, porque los pasos no
pueden modificar nada de lo que lee. `grade.sh` detecta la tarea y usa sus 65 casos ocultos.

```bash
python3 -B -m unittest -v test_long24                 # CPU, con agentes y servicios simulados
TASK=long24 WINDOW_LIMIT_MIN=180 bash window_cvtask.sh --authorised-gpu-window   # requiere autorización nueva
```

`window_lib.sh` contiene la parada, el motor de laboratorio y la restauración, compartidos con `../spec4e/`.

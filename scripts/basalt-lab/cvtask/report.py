"""Numbers-only report of a cvtask run: <run>/report.json and <run>/report.md. No prompts, code or keys are copied.

report.py <run folder> [<window folder>]
Reads logs/coord.tsv, logs/phases.tsv, grade/grade.json and, when the GPU window wrote them, window/server.log
(`docker logs -t` of the lab engine), window/samples.csv (monitor.py) and window/window.json (load and restore times).
"""
import csv
import json
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

run = Path(sys.argv[1]).resolve()
logs = run / "logs"
win = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else run / "window"
rows = list(csv.reader((logs / "coord.tsv").open(), delimiter="\t"))[1:]
spans = {r[0]: (float(r[1]), float(r[2])) for r in csv.reader((logs / "phases.tsv").open(), delimiter="\t") if r[0] != "phase"}

SUM = ("model_s", "tool_s", "input", "cached", "created", "output", "tools", "tool_errors", "compactions", "forbidden_hits")
def gate_kinds(gate):
    """Categories only: the gate text can quote a pytest line, i.e. generated code, which must not reach a report."""
    kinds = [k for k, pat in (("tests_fail", "tests fail"), ("no_progress_entry", "PROGRESS.md has no"),
                              ("no_tests_added", "no tests were added"), ("owed_tests", "tests named in PROGRESS.md"))
             if pat in gate]
    if "outside your scope" in gate:
        kinds.append("scope:" + gate.split("changed:", 1)[1].split(" . ", 1)[0].strip().replace(" ", ","))
    return kinds


phases, rejected = {}, 0
for name, rc, secs, gate, stats in rows:
    ph = name.split(".")[0]
    st = json.loads(stats) if stats.startswith("{") else {}
    p = phases.setdefault(ph, dict(tries=0, agent_s=0.0, gates=[], peak_context=0, key_seen=0, **{k: 0 for k in SUM}))
    p["tries"] += 1
    p["agent_s"] = round(p["agent_s"] + float(secs), 1)
    ok = rc == "0" and gate == "ok"
    rejected += not ok
    p["gates"].append("ok" if ok else ";".join([f"rc={rc}"] + gate_kinds(gate)))
    p["peak_context"] = max(p["peak_context"], st.get("peak_context") or 0)
    p["key_seen"] += st.get("key_seen", 0)
    for k in SUM:
        p[k] = round(p[k] + (st.get(k) or 0), 3)
for ph, (a, b) in spans.items():
    if ph in phases:
        phases[ph]["wall_s"] = round(b - a, 1)
        phases[ph]["gate_overhead_s"] = round(b - a - phases[ph]["agent_s"], 1)

# Phase 4A. The initial collection precedes the phase timer. Keep these
# independent measurements separate from the historical gate overhead.
checks = {}
if (logs / "checks.tsv").exists():
    with (logs / "checks.tsv").open() as f:
        for row in csv.DictReader(f, delimiter="\t"):
            op = row["operation"]
            if op not in {"ledger_before", "collect_before", "scope", "core", "data", "collect_after", "ledger"}:
                raise ValueError("Unexpected validation operation")
            elapsed = float(row["end"]) - float(row["start"])
            item = checks.setdefault(op, dict(calls=0, failed=0, seconds=0.0))
            item["calls"] += 1
            item["failed"] += int(row["rc"] != "0")
            item["seconds"] += elapsed
    for item in checks.values():
        item["seconds"] = round(item["seconds"], 3)

# Engine side, from the lab container's timestamped log: prefill / decode per phase.
LINE = re.compile(r"^(\S+) .*\bdone\s+pp=(\d+)/(\d+)c\s+([\d.]+)s.*?\btg=(\d+)\s+([\d.]+)t/s.*?\bttft=([\d.]+)s")
engine = {}
if (win / "server.log").exists():
    for line in (win / "server.log").open(errors="replace"):
        m = LINE.match(line)
        if not m:
            continue
        base, _, frac = m[1].rstrip("Z").partition(".")
        t = datetime.fromisoformat(f"{base}.{(frac + '000000')[:6]}+00:00").timestamp()
        ph = next((k for k, (a, b) in spans.items() if a <= t <= b + 5), "outside")
        e = engine.setdefault(ph, dict(requests=0, prompt_tokens=0, reused_tokens=0, prefill_s=0.0, decode_tokens=0,
                                       decode_s=0.0, ttft=[]))
        e["requests"] += 1
        e["prompt_tokens"] += int(m[2])
        e["reused_tokens"] += int(m[3])
        e["prefill_s"] += float(m[4])
        e["decode_tokens"] += int(m[5])
        e["decode_s"] += int(m[5]) / float(m[6]) if float(m[6]) else 0
        e["ttft"].append(float(m[7]))
    for e in engine.values():
        e["prefill_s"], e["decode_s"] = round(e["prefill_s"], 1), round(e["decode_s"], 1)
        e["decode_tps"] = round(e["decode_tokens"] / e["decode_s"], 1) if e["decode_s"] else None
        e["ttft_median_s"] = round(statistics.median(e["ttft"]), 2) if e["ttft"] else None
        e["ttft_max_s"] = max(e["ttft"]) if e["ttft"] else None
        del e["ttft"]

memory = {}
if (win / "samples.csv").exists():
    s = list(csv.DictReader((win / "samples.csv").open()))
    if s:
        memory = dict(samples=len(s), gpu_used_max_mib=max(int(r["gpu_used"]) for r in s),
                      gpu_free_min_mib=min(int(r["gpu_free"]) for r in s),
                      host_available_min_mib=min(int(r["host_available_mib"]) for r in s),
                      swap_used_max_mib=max(int(r["host_swap_used_mib"]) for r in s),
                      engine_anon_max_mib=max(int(r["anon_mib"]) for r in s))

starts = [a for a, _ in spans.values()]
ends = [b for _, b in spans.values()]
report = dict(
    run_id=(run / "run-id").read_text().strip(),
    finished=(logs / "finished").exists(), interrupted=(logs / "interrupted").exists(),
    relay_wall_s=round(max(ends) - min(starts), 1) if spans else None,
    agent_runs=len(rows), rejected_runs=rejected,
    open_phases=[l.split(":")[0] for l in (logs / "open.txt").read_text().splitlines()] if (logs / "open.txt").exists() else [],
    phases=phases, engine=engine, memory=memory,
    grade=json.loads((run / "grade/grade.json").read_text()) if (run / "grade/grade.json").exists() else None,
    window=json.loads((win / "window.json").read_text()) if (win / "window.json").exists() else None,
)
if checks:
    report["checks"] = checks
for k in ("grade",):
    if report[k]:
        report[k].pop("hidden_failing_detail", None)
(run / "report.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n")

md = [f"# cvtask run {report['run_id']}", "",
      f"- Relay wall time: {report['relay_wall_s']} s; agent runs {report['agent_runs']}, rejected {rejected}; "
      f"open phases: {', '.join(report['open_phases']) or 'none'}; finished: {report['finished']}.", ""]
if report["grade"]:
    g = report["grade"]
    md.append(f"- Hidden: {g.get('hidden_passed')}/{(g.get('hidden_passed') or 0) + (g.get('hidden_failed') or 0)}; "
              f"own tests {g.get('own_passed')} passed, {g.get('own_failed')} failed; changed files: {g.get('changed_files')}; "
              f"fuzz pow2 {g.get('fuzz_pow2', '-')}, mixed {g.get('fuzz_mixed', '-')}.")
    if "suite_rc" in g:
        md.append(f"- Repository tests passed {g['suite_passed']}, failed {g['suite_failed']}, "
                  f"skipped {g['suite_skipped']}, exit {g['suite_rc']}.")
    md.append("")
md += ["| Phase | Tries | Wall s | Agent s | Model s | Tool s | Input | Reused | Output | Peak ctx | Compactions |",
       "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
for ph in sorted(phases, key=lambda x: (len(x), x)):
    p = phases[ph]
    md.append(f"| {ph} | {p['tries']} | {p.get('wall_s', '-')} | {p['agent_s']} | {round(p['model_s'])} | {round(p['tool_s'])} | "
              f"{p['input']:.0f} | {p['cached']:.0f} | {p['output']:.0f} | {p['peak_context']} | {p['compactions']:.0f} |")
if engine:
    md += ["", "| Phase | Requests | Prompt tok | Reused tok | Prefill s | Decode tok | Decode s | Decode t/s | TTFT med / max s |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for ph in sorted(engine):
        e = engine[ph]
        md.append(f"| {ph} | {e['requests']} | {e['prompt_tokens']} | {e['reused_tokens']} | {e['prefill_s']} | "
                  f"{e['decode_tokens']} | {e['decode_s']} | {e['decode_tps']} | {e['ttft_median_s']} / {e['ttft_max_s']} |")
if checks:
    md += ["", "| Validation | Calls | Failed | Seconds |", "|---|---:|---:|---:|"]
    for op, item in checks.items():
        md.append(f"| {op} | {item['calls']} | {item['failed']} | {item['seconds']} |")
if memory:
    md += ["", "- Memory: " + ", ".join(f"{k}={v}" for k, v in memory.items())]
(run / "report.md").write_text("\n".join(md) + "\n")
print(json.dumps({k: report[k] for k in ("run_id", "relay_wall_s", "agent_runs", "rejected_runs", "open_phases")}))

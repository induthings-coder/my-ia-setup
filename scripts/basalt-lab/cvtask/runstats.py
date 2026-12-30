"""Numbers about one Claude Code stream-json run, as one JSON object on stdout. Never copies prompts, code or keys.

runstats.py <run.jsonl> [--started <epoch>] [--forbid <substring> ...]
<run.jsonl>.ts (from tsline.py) gives the arrival time of every line. Time waiting for the model counts from the start or
from the last tool result to the next assistant line; tool time counts from an assistant line to the next tool result.
"""
import argparse
import json
import sys

p = argparse.ArgumentParser()
p.add_argument("jsonl")
p.add_argument("--started", type=float)
p.add_argument("--forbid", action="append", default=[])
a = p.parse_args()

try:
    times = [float(x) for x in open(a.jsonl + ".ts")]
except FileNotFoundError:
    times = []
out = dict(turns=None, tools=0, tool_errors=0, input=None, cached=None, created=None, output=None, peak_context=0,
           compactions=0, result=None, model_s=0.0, tool_s=0.0, first_reply_s=None, forbidden_hits=0, lines=0)
prev_kind, prev_t = "start", a.started
for i, line in enumerate(open(a.jsonl, errors="replace")):
    out["lines"] += 1
    out["forbidden_hits"] += sum(s in line for s in a.forbid)
    try:
        d = json.loads(line)
    except ValueError:
        continue
    if not isinstance(d, dict):
        continue
    t = times[i] if i < len(times) else None
    kind = d.get("type")
    out["compactions"] += d.get("subtype") == "compact_boundary"
    m = d.get("message") if isinstance(d.get("message"), dict) else {}
    u = m.get("usage") or {}
    out["peak_context"] = max(out["peak_context"], sum(u.get(k) or 0 for k in
                              ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")))
    for x in m.get("content") if isinstance(m.get("content"), list) else []:
        if isinstance(x, dict):
            out["tools"] += x.get("type") == "tool_use"
            out["tool_errors"] += bool(x.get("is_error"))
    if t is not None and prev_t is not None:
        if kind == "assistant" and prev_kind in ("start", "user", "system"):
            out["model_s"] += t - prev_t
            if out["first_reply_s"] is None and a.started is not None:
                out["first_reply_s"] = round(t - a.started, 3)
        elif kind == "user" and prev_kind == "assistant":
            out["tool_s"] += t - prev_t
    if kind in ("assistant", "user", "system") and t is not None:
        if kind != "system" or prev_kind == "start":
            prev_kind, prev_t = kind, t
    if kind == "result":
        out["result"] = d.get("subtype")
        out["turns"] = d.get("num_turns")
        ru = d.get("usage") or {}
        out["input"] = ru.get("input_tokens")
        out["cached"] = ru.get("cache_read_input_tokens")
        out["created"] = ru.get("cache_creation_input_tokens")
        out["output"] = ru.get("output_tokens")
out["model_s"] = round(out["model_s"], 3)
out["tool_s"] = round(out["tool_s"], 3)
json.dump(out, sys.stdout, sort_keys=True)
print()

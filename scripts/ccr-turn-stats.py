"""Per-turn latency and throughput from a ccr log (LOG: true, LOG_LEVEL debug).

usage: python3 -I turn_stats.py <ccr-log> [HH:MM:SS-from] [HH:MM:SS-to] [--csv out.csv]

For each request: start (request body logged), first streamed chunk with content, end
("request completed"), and usage/timings from the final chunk. llama.cpp backends (Strata)
report `timings` (prefill and decode split); for cloud providers only wall-clock values exist,
so decode t/s is estimated as output_tokens / (end - first token).
"""
import json, sys, datetime as dt, statistics as st

args = [a for a in sys.argv[1:] if not a.startswith("--")]
csv_out = sys.argv[sys.argv.index("--csv") + 1] if "--csv" in sys.argv else None
log = args[0]
t_from = args[1] if len(args) > 1 else "00:00:00"
t_to = args[2] if len(args) > 2 else "23:59:59"

R = {}
def r(i): return R.setdefault(i, {"id": i})
def hms(ms): return dt.datetime.fromtimestamp(ms / 1000).strftime("%H:%M:%S")

for line in open(log, errors="replace"):
    if '"reqId"' not in line: continue
    try: d = json.loads(line)
    except Exception: continue
    rid, t = d.get("reqId"), d.get("time")
    x = r(rid)
    if d.get("type") == "request body":
        b = d.get("data") or {}
        x["t0"] = t; x["model_in"] = b.get("model")
    elif d.get("msg") == "final request":
        try: x["model_out"] = json.loads(d["request"]["body"]).get("model")
        except Exception: pass
    elif d.get("msg") == "request completed":
        x["t_end"] = t; x["status"] = d.get("res", {}).get("statusCode")
    elif d.get("type") == "recieved data":
        raw = d.get("data")
        if not isinstance(raw, str) or not raw.startswith("{"): continue
        try: c = json.loads(raw)
        except Exception: continue
        # OpenAI-style chunk (Strata) ...
        for ch in c.get("choices") or []:
            delta = ch.get("delta") or {}
            if "t_first" not in x and (delta.get("content") or delta.get("reasoning_content") or delta.get("tool_calls")):
                x["t_first"] = t
        if c.get("usage"):
            u = c["usage"]
            x["prompt"] = u.get("prompt_tokens"); x["out"] = u.get("completion_tokens")
            x["cached"] = (u.get("prompt_tokens_details") or {}).get("cached_tokens")
        if c.get("timings"): x["tm"] = c["timings"]
        # ... or Anthropic-style SSE event (cloud)
        if c.get("type") == "content_block_delta" and "t_first" not in x: x["t_first"] = t
        if c.get("type") == "message_start":
            u = (c.get("message") or {}).get("usage") or {}
            x["prompt"] = (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
            x["cached"] = u.get("cache_read_input_tokens")
        if c.get("type") == "message_delta" and c.get("usage"):
            x["out"] = c["usage"].get("output_tokens")

rows = []
for x in R.values():
    if "t0" not in x or "t_end" not in x: continue
    if not (t_from <= hms(x["t0"]) <= t_to): continue
    tm = x.get("tm") or {}
    e2e = (x["t_end"] - x["t0"]) / 1000
    ttft = (x["t_first"] - x["t0"]) / 1000 if "t_first" in x else None
    out = x.get("out") or tm.get("predicted_n")
    if tm:
        pre_n, pre_s = tm.get("prompt_n"), tm.get("prompt_ms", 0) / 1000
        dec_s = tm.get("predicted_ms", 0) / 1000
        pre_tps, dec_tps = tm.get("prompt_per_second"), tm.get("predicted_per_second")
    else:
        pre_n = (x.get("prompt") or 0) - (x.get("cached") or 0); pre_s = None; pre_tps = None
        dec_s = (x["t_end"] - x["t_first"]) / 1000 if "t_first" in x else None
        dec_tps = out / dec_s if out and dec_s else None
    rows.append(dict(start=hms(x["t0"]), req=x["id"], model=x.get("model_out") or x.get("model_in"),
                     status=x.get("status"), prompt=x.get("prompt"), cached=x.get("cached"), new=pre_n,
                     prefill_s=pre_s, prefill_tps=pre_tps, out=out, decode_s=dec_s, decode_tps=dec_tps,
                     ttft_s=ttft, e2e_s=e2e))

rows.sort(key=lambda z: z["start"])
f = lambda v, n=1: "-" if v is None else (f"{v:.{n}f}" if isinstance(v, float) else str(v))
print(f'{"start":8} {"req":6} {"st":3} {"prompt":>7} {"cached":>7} {"new":>6} {"pre s":>6} {"pre t/s":>7} {"out":>5} {"dec s":>6} {"dec t/s":>7} {"TTFT s":>7} {"E2E s":>7}')
for z in rows:
    print(f'{z["start"]:8} {z["req"]:6} {f(z["status"]):3} {f(z["prompt"]):>7} {f(z["cached"]):>7} {f(z["new"]):>6} {f(z["prefill_s"]):>6} {f(z["prefill_tps"],0):>7} {f(z["out"]):>5} {f(z["decode_s"]):>6} {f(z["decode_tps"]):>7} {f(z["ttft_s"]):>7} {f(z["e2e_s"]):>7}')

ok = [z for z in rows if z["status"] == 200]
def pct(vals, p):
    v = sorted(a for a in vals if a is not None)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))] if v else None
if ok:
    print(f"\nturns={len(ok)}  models={sorted(set(z['model'] for z in ok))}")
    for k, lab in [("ttft_s", "TTFT s"), ("e2e_s", "E2E per turn s"), ("decode_tps", "decode t/s"),
                   ("prefill_tps", "prefill t/s (new tokens)"), ("prompt", "prompt tokens"), ("out", "output tokens")]:
        v = [z[k] for z in ok if z[k] is not None]
        if v: print(f"  {lab:26} p50={f(pct(v,50))}  p90={f(pct(v,90))}  min={f(min(v))}  max={f(max(v))}")
    P = sum(z["prompt"] or 0 for z in ok); C = sum(z["cached"] or 0 for z in ok); O = sum(z["out"] or 0 for z in ok)
    busy = sum(z["e2e_s"] for z in ok)
    print(f"  totals: prompt={P}  cached={C} ({C/P:.0%})  output={O}  sum(E2E)={busy:.0f}s  "
          f"wall={ (max(R[z['req']]['t_end'] for z in ok) - min(R[z['req']]['t0'] for z in ok))/1000:.0f}s")
if csv_out:
    import csv
    with open(csv_out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

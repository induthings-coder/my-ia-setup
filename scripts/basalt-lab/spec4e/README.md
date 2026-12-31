# Phase 4E (original plan): automatic settings against 17/3

**Measured on 2026-12-31: keep the automatic settings** (17/3 was 1.3 % faster, 95 % interval -4.1 to +0.7 %). Result in
`../results/2026-12-31/spec-4e.json`. Another window needs a new explicit authorisation.

What differs: with the automatic settings Basalt creates 26 pool workers, measures 17 against 26 and keeps the faster
count (17 in most starts), and proposes up to 3 draft tokens per window. `spec: 3` limits a window to 3 rows, which is
2 drafts, and `pool-workers: 17` fixes the count. So the comparison is mostly 3 drafts against 2.

```bash
DRY_RUN=1 bash window_4e.sh --authorised-gpu-window   # preflight only, stops nothing
bash window_4e.sh --authorised-gpu-window             # stops production for about 35 min and restores it
python3 -B -m unittest -v test_spec4e                 # the whole window with doubles; port 18080 must be free
```

- 8 starts in the order auto, s3, s3, auto, s3, auto, auto, s3 (four blocks of two). `auto` is an exact copy of the
  production config; `s3` only adds the two keys.
- Each start sends identical requests: 2 warm-ups, 16 coding prompts cut at 800 tokens, a document of about 20K tokens
  with 3 turns, and one function checked with 501 cases. Cutting the answers keeps their length out of the result.
- `summary4e.py` holds the decision rule, fixed before measuring. Adopt 17/3 only if time per token drops at least 3 %,
  the 95 % interval excludes zero, 3 of 4 blocks agree, first-token time is at most 5 % worse, all functional checks pass
  and there was no memory pressure. An effect under about 3 % cannot be told from noise and does not justify a change.
- It also stops if the engine log does not confirm 3 and 2 drafts. Results go to `~/basalt-spec4e-runs/`.

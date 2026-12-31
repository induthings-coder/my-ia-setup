# Sourced by run_cvtask.sh and grade.sh when TASK=long24: 24 chained steps, a fresh reviewer every 6 steps and a fixer
# when the review lists defects. Same prompts and gates as ~/strata-poc/bench/cc/run_cc.sh (reference: 0.10.0, 2026-12-21).
# Paths the agents may change: vsx/insight/*.py, tests/insight/*.py, PROGRESS.md, REVIEW.md.
STEPS=${STEPS:-24}; REV=${REV:-6}
SPEC=${SPEC:-$BENCH/long24/SPEC.md}; PLAN=
TT=tests/insight; LEDGER=tests/insight/x.py
DOCS="SPEC.md is the contract and the plan (one '## Step N' per engineer, plus global rules G1-G8 that bind every step)"

task_files() { mkdir -p "$W/vsx/insight" "$W/tests/insight"; printf '"""Region insight layer."""\n' > "$W/vsx/insight/__init__.py"; }
task_save() {  # checkpoint folder
  mkdir -p "$1/vsx" "$1/tests"
  cp -rp vsx/insight "$1/vsx/"; cp -rp tests/insight "$1/tests/"
  find "$1" -name __pycache__ -type d -prune -exec rm -rf -- {} +
}
# The data group reads only files the scope check freezes, so a step cannot change its result. It runs once, when grading.
GATE_GROUPS=(core)

review() {  # number, first step, last step
  local r=r$1 f=f$1 try
  if ! donep "$r"; then
    ATTEMPT=$r; GATE=; local ts; ts=$(date +%s.%N)
    NTESTS=$(timed collect_before ntests) || die "initial collection failed" 7
    for try in 1 2; do
      rm -f -- "$W/REVIEW.md"; ATTEMPT=$r.$try; log "$r.$try start"
      agent "$r.$try" "$COMMON

You are the REVIEWER: adversarial, you wrote none of this. Change no code. Compare the code and tests of steps $2 to $3 with SPEC.md, rule by rule, and look for: behaviour that differs from SPEC.md, missing validation, amendments not applied everywhere, duplicated helpers, tests that assert something SPEC.md does not say, false claims in PROGRESS.md. Prove a suspicion before you report it. Write REVIEW.md: a numbered list of real defects (file, function, SPEC.md sentence, what happens instead, fix), no style remarks. If there are none, write the single line NO DEFECTS."
      # Keep the new review only; everything else goes back to the last accepted checkpoint.
      rm -f -- "$L/$r.REVIEW.md"
      [ -s "$W/REVIEW.md" ] && cp "$W/REVIEW.md" "$L/$r.REVIEW.md"
      rebuild; rm -f -- "$W/REVIEW.md"
      [ -s "$L/$r.REVIEW.md" ] && cp "$L/$r.REVIEW.md" "$W/REVIEW.md"
      GATE=; [ -s "$W/REVIEW.md" ] || GATE="REVIEW.md was not written. "
      rec "$r.$try"; [ -z "$GATE" ] && break
    done
    [ -n "$GATE" ] && { log "$r left OPEN: $GATE"; echo "$r: $GATE" >> "$L/open.txt"; }
    printf '%s\t%s\t%s\n' "$r" "$ts" "$(date +%s.%N)" >> "$L/phases.tsv"; save "$r"
  fi
  if [ -s "$L/$r.REVIEW.md" ] && ! grep -q 'NO DEFECTS' "$L/$r.REVIEW.md"; then
    phase "$f" "Review $r" 0 "You are the FIXER. REVIEW.md lists claimed defects. Check each against SPEC.md, fix the real ones in code and tests (add a test that would have caught it), reject the rest. Append '## Review $r' to PROGRESS.md: each item fixed or rejected, and why."
  fi
}

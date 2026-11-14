#!/usr/bin/env bash
# Full lab pass. Run from the ml/ folder:   bash lab/run_all.sh [vision-model-id] [lora-llm-id] ["extra local_llm.py flags"]
#   16 GB GPU (RTX A4000): bash lab/run_all.sh Qwen/Qwen2.5-VL-7B-Instruct Qwen/Qwen2.5-1.5B-Instruct "--load-4bit"
#   SMOKE=1 bash lab/run_all.sh        -> tiny, CPU-friendly plumbing check (minutes)
# Everything is resumable: re-run the same command and finished work is reused (LLM caches, prepared data).
# Results: ml/results_lab/  (RESULTS_LAB.md, *.json, figs/*.png, figs/index.html, errors/*.json)
set -uo pipefail
VLM="${1:-Qwen/Qwen2.5-VL-7B-Instruct}"
LORA="${2:-Qwen/Qwen2.5-1.5B-Instruct}"
EXTRA="${3:-}"          # use Qwen/Qwen2.5-7B-Instruct on a 24 GB+ GPU
export CIVIC_RESULTS_DIR="${CIVIC_RESULTS_DIR:-results_lab}"
export GROQ_API_KEY=unused                        # no API is called; some older scripts only check that the variable exists
export HF_HUB_DISABLE_SYMLINKS_WARNING=1
SM=""; [ "${SMOKE:-0}" = "1" ] && SM="--smoke"

step() { echo; echo "================ $1 ================"; }
fail=0
run() { "$@" || { echo "!! step failed: $*"; fail=1; }; }

step "environment"; run python gpu/check_env.py
step "prepare real Bengaluru table"
[ -f data/bengaluru_grievances_slim.csv.gz ] && echo "already present" || run python lab/prepare_bengaluru.py
if [ -z "$SM" ]; then
  step "open vision-language model fills the LLM caches (images, texts and the few-shot pothole-severity grading; cached items are skipped, a complete cache loads no model)"
  run python gpu/local_llm.py --what all --model "$VLM" $EXTRA
fi
step "text suite";    run python lab/text_suite.py $SM --lora-model "$LORA"
step "image suite";   run python lab/image_suite.py $SM
step "tabular suite (NYC, Bengaluru forecasting, rejection)"; run python lab/tabular_suite.py $SM
step "report";        run python lab/report.py
echo
[ $fail -eq 0 ] && echo "ALL DONE. Copy ml/$CIVIC_RESULTS_DIR/ back (skip models/)." || echo "FINISHED WITH FAILURES above: send the log and the partial results folder."

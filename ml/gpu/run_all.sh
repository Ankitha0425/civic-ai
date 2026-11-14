#!/usr/bin/env bash
# Full GPU pass. Run from the ml/ folder:  bash gpu/run_all.sh [vision-model-id] [extra local_llm.py flags]
#   e.g.  bash gpu/run_all.sh Qwen/Qwen2.5-VL-7B-Instruct --load-4bit      (GPUs with < 20 GB)
# Results land in ml/results_gpu/. Resumable: every step reads its cache and skips finished items, so just re-run it after a stop.
set -euo pipefail
MODEL="${1:-Qwen/Qwen2.5-VL-7B-Instruct}"
EXTRA="${2:-}"               # passed to every local_llm.py call (unquoted on purpose so several flags can be given in one string)
export CIVIC_RESULTS_DIR=results_gpu
export GROQ_MODEL="$MODEL"   # recorded in the results as the vision/text LLM that produced the cached predictions
export GROQ_API_KEY=unused  # the experiment scripts need the variable set; every prediction is already cached, so no call is made

python gpu/check_env.py
# smoke test in its own folder (fail fast); it never touches results_gpu
CIVIC_RESULTS_DIR=results_smoke python gpu/local_llm.py --what both --limit 5 --model "$MODEL" $EXTRA
rm -rf results_smoke
python gpu/local_llm.py --what both --model "$MODEL" $EXTRA          # open vision-LLM on all val+test images and texts
python image_experiments.py --epochs 8                               # CNNs + local vision-LLM + hybrid (reads the cache)
python text_experiments.py                                           # TF-IDF + local LLM + hybrid (reads the cache)
python gpu/finetune_text_bert.py                                     # fine-tuned XLM-R / MuRIL
python resolution_experiments.py                                     # NYC 311 resolution-time model (CPU is fine)
python make_report.py                                                # results_gpu/RESULTS.md + figures
echo "done: copy ml/results_gpu/ back (json, md, png; skip models/)"

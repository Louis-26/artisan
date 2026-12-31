#!/usr/bin/env bash
set -euo pipefail

# ---- Default Configuration ----
PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$PROJECT_DIR"

WORKERS=4
LLM_PRESET="claude"    # claude | chatgpt | anthropic | openai | openrouter | gemini | google
MODEL_NAME=""          # Optional override (default depends on preset)
THINKING_LEVEL="high"  # low | med | medium | high | xhigh | max
MAX_COST_USD=""        # Optional per-object max cost in USD
SKIP_DESIGN_BOARD=0    # 1: skip, 0: do not skip (default: 0)
SESSION="artisan_multi"
BASE_LOGS_DIR="logs"
DATASETS=("ArtVIP" "Stability" "ABO-Mass" "LightWheel")
CUSTOM_CASES=()

# ---- Help Message ----
usage() {
  cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Options:
  -w, --workers <NUM>            Number of parallel workers (default: 4)
  -p, --provider <TYPE>          Provider/preset: claude (default), chatgpt, anthropic, openai, openrouter, gemini, google
      --claude                   Shortcut for --provider claude (claude-opus-5-5)
      --chatgpt                  Shortcut for --provider chatgpt (gpt-6.1-sol)
  -m, --model <NAME>             Override model name (e.g. claude-opus-5-5, gpt-6.1-sol)
  -t, --thinking <LEVEL>         Thinking level: low, med, medium, high (default), xhigh, max
      --max-cost-usd <USD>       Optional per-object cost limit in USD (e.g. 4.0)
      --skip-design-board        Skip design board image generation
      --no-skip-design-board     Do not skip design board (default: enabled)
  -l, --logs-dir <DIR>           Base directory to save worker logs (default: logs)
  -d, --dataset <NAME...>        Specify datasets to run (e.g. Function_Added; default: ArtVIP Stability ABO-Mass LightWheel)
  -c, --case <NAME...>           Specify case names to run (default: --all)
      --all                      Run all cases in the dataset (default)
  -s, --session <NAME>           tmux session name (default: artisan_multi)
  -h, --help                     Show this help message and exit

Examples:
  $(basename "$0") --workers 6 --claude --skip-design-board --dataset Stability --logs-dir logs
  $(basename "$0") -w 2 -p chatgpt --no-skip-design-board -d Stability ABO-Mass
EOF
  exit 0
}

# ---- Parse Command Line Arguments ----
CUSTOM_DATASETS=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    -w|--workers)
      WORKERS="$2"
      shift 2
      ;;
    -p|--provider)
      case "$(echo "$2" | tr '[:upper:]' '[:lower:]')" in
        claude|anthropic|chatgpt|openai|openrouter|gemini|google)
          LLM_PRESET="$(echo "$2" | tr '[:upper:]' '[:lower:]')"
          ;;
        *)
          echo "Error: Unknown provider '$2'. Choose: claude, chatgpt, anthropic, openai, openrouter, gemini, google." >&2
          exit 1
          ;;
      esac
      shift 2
      ;;
    --claude)
      LLM_PRESET="claude"
      shift
      ;;
    --chatgpt)
      LLM_PRESET="chatgpt"
      shift
      ;;
    -m|--model)
      MODEL_NAME="$2"
      shift 2
      ;;
    -t|--thinking|--thinking-level)
      case "$(echo "$2" | tr '[:upper:]' '[:lower:]')" in
        low|med|medium|high|xhigh|max) THINKING_LEVEL="$(echo "$2" | tr '[:upper:]' '[:lower:]')" ;;
        *) echo "Error: Unknown thinking level '$2'. Choose from: low, med, medium, high, xhigh, max." >&2; exit 1 ;;
      esac
      shift 2
      ;;
    --max-cost-usd|--max-cost)
      MAX_COST_USD="$2"
      shift 2
      ;;
    --skip-design-board)
      SKIP_DESIGN_BOARD=1
      shift
      ;;
    --no-skip-design-board)
      SKIP_DESIGN_BOARD=0
      shift
      ;;
    -l|--logs-dir|--log-dir)
      BASE_LOGS_DIR="$2"
      shift 2
      ;;
    -s|--session)
      SESSION="$2"
      shift 2
      ;;
    -d|--dataset)
      shift
      while [[ $# -gt 0 && ! "$1" =~ ^- ]]; do
        CUSTOM_DATASETS+=("$1")
        shift
      done
      ;;
    -c|--case)
      shift
      while [[ $# -gt 0 && ! "$1" =~ ^- ]]; do
        CUSTOM_CASES+=("$1")
        shift
      done
      ;;
    --all)
      CUSTOM_CASES=()
      shift
      ;;
    -h|--help)
      usage
      ;;
    *)
      echo "Unknown option: $1" >&2
      usage
      ;;
  esac
done

if [[ ${#CUSTOM_DATASETS[@]} -gt 0 ]]; then
  DATASETS=("${CUSTOM_DATASETS[@]}")
fi

# ---- Model Args Setup ----
case "$LLM_PRESET" in
  claude|anthropic)
    PROVIDER="anthropic"
    EFFECTIVE_MODEL="${MODEL_NAME:-claude-opus-5-5}"
    ;;
  chatgpt|openai)
    PROVIDER="openai"
    EFFECTIVE_MODEL="${MODEL_NAME:-gpt-6.1-sol}"
    ;;
  *)
    PROVIDER="$LLM_PRESET"
    EFFECTIVE_MODEL="$MODEL_NAME"
    ;;
esac

MODEL_ARGS="--provider $PROVIDER"
if [[ -n "$EFFECTIVE_MODEL" ]]; then
  MODEL_ARGS+=" --model $EFFECTIVE_MODEL"
fi
MODEL_ARGS+=" --thinking $THINKING_LEVEL"
if [[ -n "$MAX_COST_USD" ]]; then
  MODEL_ARGS+=" --max-cost-usd $MAX_COST_USD"
fi

if [[ ${#CUSTOM_CASES[@]} -gt 0 ]]; then
  TARGET_ARGS="--case ${CUSTOM_CASES[*]}"
else
  TARGET_ARGS="--all"
fi

ENV_PREFIX="ARTISAN_RENDER_DEVICE=cpu"
if [[ "$SKIP_DESIGN_BOARD" -eq 1 ]]; then
  ENV_PREFIX="ARTISAN_SKIP_DESIGN_BOARD=1 $ENV_PREFIX"
fi

# Ensure per-dataset log directories exist
for d in "${DATASETS[@]}"; do
  mkdir -p "$BASE_LOGS_DIR/$d"
done

echo "=================================================="
echo " Artisan Multi-CPU Generation"
echo "=================================================="
echo " tmux Session      : $SESSION"
echo " Workers           : $WORKERS"
echo " LLM Preset        : $LLM_PRESET ($MODEL_ARGS)"
echo " Thinking Level    : $THINKING_LEVEL"
echo " Max Cost (USD)    : ${MAX_COST_USD:-unlimited}"
echo " Skip Design Board : $([[ $SKIP_DESIGN_BOARD -eq 1 ]] && echo 'YES' || echo 'NO')"
echo " Base Logs Dir     : $BASE_LOGS_DIR"
echo " Datasets          : ${DATASETS[*]}"
echo " Target Cases      : $TARGET_ARGS"
for d in "${DATASETS[@]}"; do
  echo "   - $d logs -> $BASE_LOGS_DIR/$d/"
done
echo "=================================================="

# ---- Launch Workers in tmux ----
tmux kill-session -t "$SESSION" 2>/dev/null || true
tmux new-session -d -s "$SESSION" -n progress

PROGRESS=""
for d in "${DATASETS[@]}"; do
  out=$(.artisan/venv/bin/python benchmark/run.py --dataset "$d" $MODEL_ARGS --all --dry-run 2>/dev/null \
        | python3 -c 'import json,sys; print(json.load(sys.stdin)["outputs"])' 2>/dev/null || echo "outputs/$d")
  PROGRESS+="echo '=== Dataset: $d ==='; bash benchmark/progress.sh $out benchmark/data/$d; echo ''; "
done

for i in $(seq "$WORKERS"); do
  WORKER_CMD=""
  for d in "${DATASETS[@]}"; do
    d_log="$BASE_LOGS_DIR/$d/gen_${SESSION}_w$i.log"
    WORKER_CMD+="{ $ENV_PREFIX .artisan/venv/bin/python benchmark/run.py --dataset $d $MODEL_ARGS $TARGET_ARGS; } 2>&1 | tee -a \"$d_log\"; "
  done
  tmux new-window -t "$SESSION" -n "w$i" "$WORKER_CMD exec bash"
  sleep 5   # Stagger start-up so workers do not race for the same first case lock
done

# Progress monitor window: refresh status every 30s
tmux send-keys -t "$SESSION:progress" "while :; do clear; $PROGRESS sleep 30; done" Enter
echo "Started $WORKERS workers in tmux session '$SESSION'."
echo "Attach with: tmux attach -t $SESSION"

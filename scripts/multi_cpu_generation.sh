#!/usr/bin/env bash
set -euo pipefail

# ---- Default Configuration ----
PROJECT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)
cd "$PROJECT_DIR"

WORKERS=4
LLM_PRESET="claude"    # claude | chatgpt
SKIP_DESIGN_BOARD=0    # 1: skip, 0: do not skip (default: 0)
SESSION="artisan_multi"
BASE_LOGS_DIR="logs"
DATASETS=("ArtVIP" "Stability" "ABO-Mass" "LightWheel")

# ---- Help Message ----
usage() {
  cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Options:
  -w, --workers <NUM>            Number of parallel workers (default: 4)
  -p, --provider <TYPE>          LLM preset: 'claude' (default) or 'chatgpt'
      --claude                   Shortcut for --provider claude (claude-opus-5-5)
      --chatgpt                  Shortcut for --provider chatgpt (gpt-6.1-sol)
      --skip-design-board        Skip design board image generation
      --no-skip-design-board     Do not skip design board (default: enabled)
  -l, --logs-dir <DIR>           Base directory to save worker logs (default: logs)
  -d, --dataset <NAME...>        Specify datasets to run (default: ArtVIP Stability ABO-Mass LightWheel)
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
        claude|anthropic) LLM_PRESET="claude" ;;
        chatgpt|openai)   LLM_PRESET="chatgpt" ;;
        *) echo "Error: Unknown LLM preset '$2'. Choose 'claude' or 'chatgpt'." >&2; exit 1 ;;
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
if [[ "$LLM_PRESET" == "claude" ]]; then
  MODEL_ARGS="--provider anthropic --model claude-opus-5-5 --thinking high"
else
  MODEL_ARGS="--provider openai --model gpt-6.1-sol --thinking high"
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
echo " Skip Design Board : $([[ $SKIP_DESIGN_BOARD -eq 1 ]] && echo 'YES' || echo 'NO')"
echo " Base Logs Dir     : $BASE_LOGS_DIR"
echo " Datasets          : ${DATASETS[*]}"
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
    WORKER_CMD+="{ $ENV_PREFIX .artisan/venv/bin/python benchmark/run.py --dataset $d $MODEL_ARGS --all; } 2>&1 | tee -a \"$d_log\"; "
  done
  tmux new-window -t "$SESSION" -n "w$i" "$WORKER_CMD exec bash"
  sleep 5   # Stagger start-up so workers do not race for the same first case lock
done

# Progress monitor window: refresh status every 30s
tmux send-keys -t "$SESSION:progress" "while :; do clear; $PROGRESS sleep 30; done" Enter
echo "Started $WORKERS workers in tmux session '$SESSION'."
echo "Attach with: tmux attach -t $SESSION"

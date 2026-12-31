# Baseline reproduction
## step 0: Create a conda environment
```bash
conda create -n artisan python=3.13 -y
conda activate artisan
pip install -U "huggingface_hub[cli]"
```

## step 1: Configure the environment
```bash
cd $(git rev-parse --show-toplevel)
./install.sh
```

## step 2: Download the dataset
set up Hugging Face token in the environment variable `HF_TOKEN`
```bash
cd $(git rev-parse --show-toplevel)
hf download mastercai/Artisan-Benchmark \
    --repo-type dataset \
    --local-dir ./benchmark/data
```

## step 3: Prerequisites check
### API key check
```bash
# test OPENAI API key
cd $(git rev-parse --show-toplevel)
bash scripts/check_OPENAI_API.sh

# test ANTHROPIC API key
bash scripts/check_ANTHROPIC_API.sh
```

### Directory alignment check
Make sure the directory of `cache_dir` and `blender` under `.artisan/config.toml` is consistent with the environmental setting

## step 4: Generate the baseline results
Open a tmux session to ensure steady execution.
```bash
cd $(git rev-parse --show-toplevel)
tmux new -s artisan_experiment
conda activate artisan
```

Tunable hyperparameters(default parameters from [config.toml](../.artisan/config.toml)):
- `DATASET`: ArtVIP, LightWheel, Stability, ABO-Mass
- `MODEL_NAME`: gpt-6-astra, gpt-6.1-sol, claude-opus-5, ...(any model from Anthropic/OpenAI supported by the Artisan framework)
- `THINKING_LEVEL`: low, medium, high
- `--case/--all`: specify the case number to run, or run all cases with `--all`
- `ARTISAN_SKIP_DESIGN_BOARD=1`: skip the design board generation(dependent on availability of OpenAI API key)


scripts parameters:
- `-w, --workers <NUM>`: Number of parallel tmux workers (`multi_cpu_generation.sh` only, default: `4`)
- `-p, --provider <TYPE>`: LLM provider/preset: `claude` (default), `chatgpt`, `anthropic`, `openai`, `openrouter`, `gemini`, `google`
- `--claude` / `--chatgpt`: Shortcuts for `--provider claude` (`claude-opus-5-5`) or `--provider chatgpt` (`gpt-6.1-sol`)
- `-m, --model <NAME>`: Override model name (e.g. `claude-opus-5-5`, `gpt-6.1-sol`)
- `-t, --thinking <LEVEL>`: Thinking level: `low`, `med`, `medium`, `high` (default), `xhigh`, `max`
- `--max-cost-usd <USD>`: Optional per-object cost limit in USD (default: unlimited)
- `--skip-design-board` / `--no-skip-design-board`: Whether to skip design board image generation (default: `--no-skip-design-board`)
- `-l, --logs-dir <DIR>`: Base directory to save worker logs (default: `logs`)
- `-d, --dataset <NAME...>`: Datasets to run, e.g. `Function_Added` (default: `ArtVIP Stability ABO-Mass LightWheel`)
- `-c, --case <NAME...>` / `--all`: Specific case names to run, or `--all` for all cases (default: `--all`)
- `-s, --session <NAME>`: tmux session name (default: `artisan_single` / `artisan_multi`)
- `-h, --help`: Show help message and exit


### single cpu
scripts: [single_cpu_generation.sh](../scripts/single_cpu_generation.sh)

```bash
bash scripts/single_cpu_generation.sh \
    --<PROVIDER> \
    --model <MODEL_NAME> \
    --thinking <THINKING_LEVEL> \
    --max-cost-usd <USD> \
    --no-skip-design-board \
    --dataset <DATASET> \
    --logs-dir <LOGS_DIR> \
    --all \
    --session <SESSION_NAME>
```



```bash
cd $(git rev-parse --show-toplevel)
# run all cases with default model gpt-6-astra as and thinking level high
bash scripts/single_cpu_generation.sh \
    --chatgpt \
    --dataset <DATASET> \
    --no-skip-design-board \
    --logs-dir logs  

.artisan/venv/bin/python benchmark/run.py \
    --dataset <DATASET> \
    --all \
    --model <MODEL_NAME> \
    --thinking <THINKING_LEVEL>

# ArtVIP
.artisan/venv/bin/python benchmark/run.py --dataset ArtVIP --all
# use gpt-6.1-sol 
.artisan/venv/bin/python benchmark/run.py \
    --dataset ArtVIP \
    --model gpt-6.1-sol \
    --thinking high \
    --all

# LightWheel
.artisan/venv/bin/python benchmark/run.py \
    --dataset LightWheel \
    --model claude-opus-5-5 \
    --provider anthropic \
    --thinking high \
    --all

# Stability
.artisan/venv/bin/python benchmark/run.py \
    --dataset Stability \
    --model claude-opus-5-5 \
    --provider anthropic \
    --thinking high \
    --all

# ABO-Mass
.artisan/venv/bin/python benchmark/run.py \
    --dataset ABO-Mass \
    --model claude-opus-5-5 \
    --provider anthropic \
    --thinking high \
    --all
```








### multiple cpu parallelization
- scripts: [multi_cpu_generation.sh](../scripts/multi_cpu_generation.sh) 

parameters:
- `workers`: number of workers to run in parallel
- `--claude`: use claude model, otherwise use openai model
- `--skip-design-board`: skip the design board generation(dependent on availability of OpenAI API key)
- `--dataset`: specify the dataset to run, can be multiple datasets
- `--logs-dir`: specify the logs directory

```bash
cd $(git rev-parse --show-toplevel)
bash scripts/multi_cpu_generation.sh \
    --workers 16 \
    --claude \
    --skip-design-board \
    --dataset Stability ABO-Mass \
    --logs-dir logs  
```

check the current progress
```bash
bash benchmark/progress.sh <OUTPUTS_DIR> <DATASET_DIR>
# by default, <OUTPUTS_DIR> is outputs/<DATASET>/<METHOD>, and <DATASET_DIR> is benchmark/data/<DATASET>
# example
bash benchmark/progress.sh \ 
    outputs/ArtVIP/Artisan_GPT-6.1-Sol \
    benchmark/data/ArtVIP
```

clear the logs if needed
```bash
cd $(git rev-parse --show-toplevel)
rm -rf logs/*
```

## step 5: Evaluate the results
evaluation command template
```bash
.artisan/venv/bin/python benchmark/Evaluation/<CRITERION>/evaluate.py \
    --dataset <DATASET> \
    --method <MODEL_NAME>
```


Examples
```bash
cd $(git rev-parse --show-toplevel)
# evaluate on fidelity
.artisan/venv/bin/python benchmark/Evaluation/Fidelity/evaluate.py \
    --dataset ArtVIP \
    --method Artisan_GPT-6.1-Sol

# evaluate on collision
.artisan/venv/bin/python benchmark/Evaluation/Collision/evaluate.py \
    --dataset ArtVIP \
    --method Artisan_GPT-6.1-Sol

# evaluate on stability
.artisan/venv/bin/python benchmark/Evaluation/Stability/evaluate.py \
    --method Artisan_Claude-Opus-5-5


# evaluate on mass
.artisan/venv/bin/python benchmark/Evaluation/Mass/evaluate.py \ 
    --method Artisan_Claude-Opus-5-5

```

## step 6: Visualize the results
```bash
cd $(git rev-parse --show-toplevel)
./run.sh viewer
# shut down the website
fuser -k 8765/tcp
```

## step 7: interact with the assets in Mujoco
Download the asset directory `native`, drag to Mujoco





# Additional functions integration
Without severe visual appearance degradation, we hope more sophisticated functionality can be achieved for generated 3D objects
- 1. part lock controlled by one-time button
    - Press-to-release latch — Pressing the button releases the bottle lid. The lid stays open until pushed closed.
- 2. part lock controlled by constant-time button
    - Hold-to-release lock — Holding the button lets the suitcase handle slide. Releasing it lets the handle lock at the next notch.
- 3. part lock controlled by knob switch
    - Rotary lock — Turning the cabinet knob a quarter turn clears the latch so the door can be pulled open. 
- 4. part motion eligibility dependency on other parts
    - Motion interlock — Opening either file drawer locks the other until the first drawer is closed. 
- 5. conditional motion on other parts
    - Conditional motion — The chair backrest only moves when the seat is in a specific position.
- 6. motion plausibility given part collision or external forces
    - Hinged door — In simulation, a 10 N push at the handle opens the door to 30° in 1 s. After release, the door keeps swinging and reaches 76° by 5 s as hinge damping slows it down.

generate the 3D assets with the new dataset
```bash 
bash scripts/multi_cpu_generation.sh \
    --claude \
    --model claude-opus-5-5 \
    --thinking high \
    --no-skip-design-board \
    --dataset Function_Added \
    --logs-dir logs \
    --all \
    --session artisan_multi \
    --workers 16
```





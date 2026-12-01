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

### single cpu

```bash
# Generation command template
.artisan/venv/bin/python benchmark/run.py \ 
    --dataset <DATASET> \
    --all --model <MODEL_NAME> \
    --thinking <THINKING_LEVEL>
```


```bash
# run all cases with default model gpt-6-astra as and thinking level high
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

```

## step 7: interact with the assets in Mujoco
Download the asset directory
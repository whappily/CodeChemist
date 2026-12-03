# CodeChemist

CodeChemist selects among generated programs in multiple languages using execution results and abstract syntax tree (AST) similarity. The experiments cover Ag-LiveCodeBench-X, MultiPL-E HumanEval, and MBPP.

## Setup

Use Python 3.12 or later and a runtime or container for each language you evaluate.

```bash
git clone --branch icml --recurse-submodules https://github.com/whappily/CodeChemist.git
cd CodeChemist
python3 -m venv .venv
source .venv/bin/activate
python -m pip install aiohttp numpy pandas fastparquet jsonlines tqdm mmengine sacrebleu scikit-learn tree-sitter-language-pack==0.13.0 huggingface_hub
```

Configure the model service in [models/model_base.py](models/model_base.py). For local checkpoints, see the directory layout in [utils/path_utils.py](utils/path_utils.py).

## Data

Download [Ag-LiveCodeBench-X](https://huggingface.co/datasets/nuprl/Ag-LiveCodeBench-X) or [MultiPL-E](https://huggingface.co/datasets/nuprl/MultiPL-E) for your experiment.

```bash
hf download nuprl/Ag-LiveCodeBench-X --repo-type dataset --local-dir datasets/Ag-LiveCodeBench-X
hf download nuprl/MultiPL-E --repo-type dataset --local-dir datasets/MultiPL-E
```

Ag-LiveCodeBench-X reads `datasets/Ag-LiveCodeBench-X/data/*.parquet` by default. For MultiPL-E, check `datapath` in the relevant [experiment configuration](configs/) and prepare the required Python JSONL files, prompts (`*-pyprompt.jsonl`), and generated tests under `datasets/multiple/`.

## Experiments

Generate Python and C++ candidates for Ag-LiveCodeBench-X.

```bash
bash generate.sh Qwen2_5_32B python+cpp livecodex
```

Execute the candidates separately and place `python_out.jsonl` and the target language's `<language>_out.jsonl` under `<output-root>/<benchmark-dir>/<model>/out/`. Each JSONL record contains a `task_id` and a `results` mapping from candidate IDs to lists of test outputs. Lua evaluation requires `datasets/luaunit/luaunit.lua`, and some C++ test-generation steps require `cppout.h` in the repository root.

Run candidate selection once those files are available.

```bash
bash select.sh Qwen2_5_32B python+cpp livecodex
```

Both scripts take `[model] [language] [benchmark]` and accept `+` to join multiple models or languages. The benchmark arguments `livecodex`, `humaneval`, and `mbpp` map to the output subdirectories `livecodex`, `multiple`, and `mbppx`, respectively. Set `DRY_RUN=1` to preview either command.

The output root defaults to `../outputs/` and can be set with `OUTPUT_ROOT`. Selection writes `<output-root>/<benchmark-dir>/<model>/Ours1/<language>_Ours1.jsonl`.

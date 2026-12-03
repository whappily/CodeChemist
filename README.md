# CodeChemist

CodeChemist 结合程序执行结果和抽象语法树（AST）相似度，从多语言代码生成的结果中选择候选程序。实验覆盖 Ag-LiveCodeBench-X、MultiPL-E HumanEval 和 MBPP。

## 安装

在 Python 3.12 或更高版本的环境中运行以下命令。

```bash
git clone --branch icml --recurse-submodules https://github.com/whappily/CodeChemist.git
cd CodeChemist
python3 -m venv .venv
source .venv/bin/activate
python -m pip install aiohttp numpy pandas fastparquet jsonlines tqdm mmengine sacrebleu scikit-learn tree-sitter-language-pack==0.13.0 huggingface_hub
```

执行候选程序需要相应语言的运行环境或容器。

## 数据准备

按实验需要下载 [Ag-LiveCodeBench-X](https://huggingface.co/datasets/nuprl/Ag-LiveCodeBench-X) 或 [MultiPL-E](https://huggingface.co/datasets/nuprl/MultiPL-E)。

```bash
hf download nuprl/Ag-LiveCodeBench-X --repo-type dataset --local-dir datasets/Ag-LiveCodeBench-X
hf download nuprl/MultiPL-E --repo-type dataset --local-dir datasets/MultiPL-E
```

Ag-LiveCodeBench-X 默认读取 `datasets/Ag-LiveCodeBench-X/data/*.parquet`。MultiPL-E 的 Parquet 文件位置由 [实验配置](configs/) 中的 `datapath` 指定。按所选配置另行准备 `datasets/multiple/` 下的 Python JSONL、`*-pyprompt.jsonl` 和生成的测试用例。

模型服务的配置入口见 [models/model_base.py](models/model_base.py)。本地模型放在 `local_models/`，目录名见 [utils/path_utils.py](utils/path_utils.py)。

## 运行实验

以下示例在 Ag-LiveCodeBench-X 上生成 Python 和 C++ 候选程序。

```bash
bash generate.sh Qwen2_5_32B python+cpp livecodex
```

单独执行候选程序，将 `python_out.jsonl` 和目标语言的 `<语言>_out.jsonl` 放入 `../outputs/<数据集目录>/<模型>/out/`，再运行选择脚本。Lua 执行需要 `datasets/luaunit/luaunit.lua`，部分 C++ 测试生成步骤需要项目根目录下的 `cppout.h`。

```bash
bash select.sh Qwen2_5_32B python+cpp livecodex
```

两个脚本均接收 `[模型] [语言] [数据集]`，多个模型或语言用 `+` 分隔。参数 `livecodex`、`humaneval`、`mbpp` 分别对应输出子目录 `livecodex`、`multiple`、`mbppx`。

输出根目录默认为 `../outputs/`，可通过 `OUTPUT_ROOT` 设置。选择结果写入 `<输出根目录>/<数据集目录>/<模型>/Ours1/<语言>_Ours1.jsonl`。设置 `DRY_RUN=1` 可预览命令。

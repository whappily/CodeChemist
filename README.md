# CodeChemist

多语言代码生成与候选选择实验代码，结合执行结果和 AST 相似度选择候选程序。支持 Ag-LiveCodeBench-X、MultiPL-E HumanEval 和 MBPP。

## 环境准备

使用 Python 3.12+，在项目根目录执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install aiohttp numpy pandas fastparquet jsonlines tqdm mmengine sacrebleu scikit-learn tree-sitter-language-pack huggingface_hub
```

执行候选程序时，还需准备对应语言的运行环境或容器。

## 数据集下载

数据来源：[Ag-LiveCodeBench-X](https://huggingface.co/datasets/nuprl/Ag-LiveCodeBench-X)、[MultiPL-E（HumanEval / MBPP）](https://huggingface.co/datasets/nuprl/MultiPL-E)。按需下载：

```bash
hf download nuprl/Ag-LiveCodeBench-X --repo-type dataset --local-dir datasets/Ag-LiveCodeBench-X
hf download nuprl/MultiPL-E --repo-type dataset --local-dir datasets/MultiPL-E
```

LiveCodeBench 默认读取 `datasets/Ag-LiveCodeBench-X/data/*.parquet`。MultiPL-E 下载后，需将 `configs/multipl_e_*.py` 中的 `datapath` 指向对应的 `humaneval-<语言>` 或 `mbpp-<语言>` 目录。

当前配置还引用 `datasets/multiple/` 下的 Python JSONL、`*-pyprompt.jsonl` 和部分生成的测试数据；这些是项目预处理或实验产物，**上述下载命令不会生成这些文件**，需另行准备或调整配置。

## 运行

运行前修改：

- `configs/`：数据路径、输出路径及采样参数。
- `utils/path_utils.py`：数据集路径映射。

按所选模型在运行环境中设置凭据：

| 调用方式 | 环境变量 |
| --- | --- |
| o1-mini / o4-mini（bianxie.ai） | `BIANXIE_API_KEY` |
| GPT-4o mini（a8.hk） | `A8_API_KEY` |
| DeepSeek | `DEEPSEEK_API_KEY` |
| Qwen 兼容服务 | `QWEN_API_BASE`（例如 `http://127.0.0.1:8000/v1`），服务要求鉴权时设置 `QWEN_API_KEY` |
| DSPy 的 GPT-4o mini | `OPENAI_API_KEY`，使用兼容服务时可设置 `OPENAI_API_BASE` |

需要通过上游 Ag-LiveCodeBench-X 脚本执行评测时，先运行 `git submodule update --init`。

路径以项目目录为基准解析，不再依赖本机用户名或主机名：数据集放在 `datasets/`，Qwen 模型放在 `local_models/Qwen/`，Llama 模型放在 `local_models/`，微调模型放在 `local_models/sft/`。模型目录名见 `utils/path_utils.py`；已有资源也可以通过目录软链接接入，`local_models/` 已加入 Git 忽略规则。

实验输出默认放在项目上一级的 `../outputs/`，生成与选择阶段均可用 `OUTPUT_ROOT` 覆盖；相对值按项目目录解析。Lua 执行需要准备 `datasets/luaunit/luaunit.lua`，部分 C++ 测试生成函数还需要项目根目录的 `cppout.h`，这两个资源目前未随仓库提供。

当前代码仍有旧模块引用（如 `from pathlib import path_utils`），运行生成流程前需修正这些引用。

```bash
# 生成候选代码
bash generate.sh Qwen2_5_32B python+cpp livecodex

# 准备候选程序的执行记录后，再进行选择
bash select.sh Qwen2_5_32B python+cpp livecodex
```

参数顺序为 `[模型] [语言] [数据集]`，默认值为 `Qwen2_5_32B python livecodex`。数据集可选 `livecodex`、`humaneval`、`mbpp`；多个模型或语言用 `+` 连接。

选择阶段需要候选代码，以及 `../outputs/<数据集目录>/<模型>/out/` 下的 `python_out.jsonl` 和目标语言的 `<语言>_out.jsonl`。数据集目录分别为 `livecodex`、`multiple`、`mbppx`；执行记录需通过对应执行流程另行生成，`generate.sh` 不会完整准备这些记录。

选择结果写入 `../outputs/<数据集目录>/<模型>/Ours1/<语言>_Ours1.jsonl`。可用 `OUTPUT_ROOT` 指定生成与选择阶段的输出根目录。

```bash
DRY_RUN=1 bash generate.sh   # 仅查看命令
bash generate.sh --help
bash select.sh --help
```

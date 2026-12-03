#!/usr/bin/env bash
# 生成候选代码；模型 API 和数据路径沿用项目中的 Python 配置。
set -euo pipefail

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
    cat <<'EOF'
用法：./generate.sh [模型] [语言] [数据集]
默认：Qwen2_5_32B python livecodex
数据集：livecodex、humaneval、mbpp
模型和语言可用 + 连接，例如 Qwen2_5_32B+deepseek、python+cpp。

示例：
  ./generate.sh Qwen2_5_32B python+cpp livecodex
  ./generate.sh Qwen2_5_32B cpp humaneval
  DRY_RUN=1 ./generate.sh
  PYTHON_BIN=/path/to/venv/bin/python ./generate.sh

PYTHON_BIN 指定 Python 解释器（需要 Python 3.12+ 和项目依赖）。
DRY_RUN=1 仅打印命令，不调用模型或写入实验结果。
LiveCodeBench 的 python 生成入口还会运行项目原有的测试用例生成步骤。
运行前需准备数据集，并配置 models/model_base.py 中的模型服务。
后续 select.sh 调用现有 uncertainty 自适应选择；还需准备各语言的 out/*_out.jsonl 执行记录。
EOF
    exit 0
fi

if (( $# > 3 )); then
    echo '参数过多；用 ./generate.sh --help 查看用法。' >&2
    exit 2
fi

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
model="${1:-${MODEL:-Qwen2_5_32B}}"
languages="${2:-${LANGUAGES:-python}}"
benchmark="${3:-${BENCHMARK:-livecodex}}"
python_bin="${PYTHON_BIN:-python3}"
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"

case "$benchmark" in
    livecodex|ag_livecodebench_x)
        # 直接调用函数，避开原 CLI 丢弃一个位置参数的问题。
        command=("$python_bin" -u -c
            'import sys; from scripts.run_livecodebench import stage1s; stage1s(*sys.argv[1:])'
            "$model" "$languages")
        ;;
    humaneval|multipl_e_humaneval)
        command=("$python_bin" -u -m scripts.run_experiment stage1s
            multipl_e_humaneval "$model" "$languages")
        ;;
    mbpp|multipl_e_mbpp)
        command=("$python_bin" -u -m scripts.run_experiment stage1s
            multipl_e_mbpp "$model" "$languages")
        ;;
    *) echo "未知数据集：$benchmark；支持 livecodex、humaneval、mbpp。" >&2; exit 2 ;;
esac

printf '生成命令：'
printf ' %q' "${command[@]}"
printf '\n'
if [[ "${DRY_RUN:-0}" == "1" ]]; then
    exit 0
fi
if ! command -v "$python_bin" >/dev/null 2>&1; then
    echo "找不到 Python：$python_bin；请使用 PYTHON_BIN 指定解释器。" >&2
    exit 1
fi
"$python_bin" -c 'import sys; sys.exit("需要 Python 3.12 或更高版本。") if sys.version_info < (3, 12) else None'
exec "${command[@]}"

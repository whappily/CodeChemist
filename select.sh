#!/usr/bin/env bash
# 使用已有候选代码和测试用例选择最佳代码，不重新生成候选代码。
set -euo pipefail

if [[ "${1:-}" == "--help" || "${1:-}" == "-h" ]]; then
    cat <<'EOF'
用法：./select.sh [模型] [语言] [数据集]
默认：Qwen2_5_32B python livecodex
数据集：livecodex、humaneval、mbpp
模型和语言可用 + 连接，必须与生成阶段一致。

示例：
  ./select.sh Qwen2_5_32B python+cpp livecodex
  ./select.sh Qwen2_5_32B cpp humaneval
  DRY_RUN=1 ./select.sh
  PYTHON_BIN=/path/to/venv/bin/python ./select.sh

PYTHON_BIN 指定 Python 解释器（需要 Python 3.12+ 和项目依赖）。
选择依赖：numpy pandas jsonlines tqdm mmengine sacrebleu scikit-learn tree-sitter-language-pack。
DRY_RUN=1 仅打印命令，不执行候选代码或写入选择结果。
使用 uncertainty/cluster_analysis.py 已有的自适应选择逻辑：
执行聚类和 AST 聚类一致时投票，否则使用 Python 执行记录做跨语言选择。
运行前需准备候选代码及 out/python_out.jsonl、out/<语言>_out.jsonl。
OUTPUT_ROOT 指定实验输出根目录，默认 ../outputs。
CODE_ROOT 指定 LiveCodeBench 候选代码根目录，默认 <OUTPUT_ROOT>/livecodex_code。
AST_SIMILARITY 指定现有 AST 相似度阈值，默认 70。
选择结果写入 <OUTPUT_ROOT>/<数据集>/<模型>/Ours1/<语言>_Ours1.jsonl。
EOF
    exit 0
fi

if (( $# > 3 )); then
    echo '参数过多；用 ./select.sh --help 查看用法。' >&2
    exit 2
fi

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
model="${1:-${MODEL:-Qwen2_5_32B}}"
languages="${2:-${LANGUAGES:-python}}"
benchmark="${3:-${BENCHMARK:-livecodex}}"
python_bin="${PYTHON_BIN:-python3}"
export PYTHONPATH="$PWD${PYTHONPATH:+:$PYTHONPATH}"
output_root="${OUTPUT_ROOT:-$(dirname -- "$PWD")/outputs}"
code_root="${CODE_ROOT:-$output_root/livecodex_code}"
ast_similarity="${AST_SIMILARITY:-70}"

case "$benchmark" in
    livecodex|ag_livecodebench_x)
        dataset_dir=livecodex
        command=("$python_bin" -u -c
            'import sys; from uncertainty.cluster_analysis import bestofn_livecode; [bestofn_livecode(name, language, "livecodex", float(sys.argv[5]), base=sys.argv[3], codebase=sys.argv[4]) for name in sys.argv[1].split("+") for language in sys.argv[2].split("+")]'
            "$model" "$languages" "$output_root" "$code_root" "$ast_similarity")
        ;;
    humaneval|multipl_e_humaneval)
        dataset_dir=multiple
        command=("$python_bin" -u -c
            'import sys; from uncertainty.cluster_analysis import bestofn; [bestofn(name, language, "multiple", float(sys.argv[4]), base=sys.argv[3]) for name in sys.argv[1].split("+") for language in sys.argv[2].split("+")]'
            "$model" "$languages" "$output_root" "$ast_similarity")
        ;;
    mbpp|multipl_e_mbpp)
        dataset_dir=mbppx
        command=("$python_bin" -u -c
            'import sys; from uncertainty.cluster_analysis import bestofn; [bestofn(name, language, "mbppx", float(sys.argv[4]), base=sys.argv[3]) for name in sys.argv[1].split("+") for language in sys.argv[2].split("+")]'
            "$model" "$languages" "$output_root" "$ast_similarity")
        ;;
    *) echo "未知数据集：$benchmark；支持 livecodex、humaneval、mbpp。" >&2; exit 2 ;;
esac

printf '选择命令：'
printf ' %q' "${command[@]}"
printf '\n'
if [[ "${DRY_RUN:-0}" == "1" ]]; then
    exit 0
fi
IFS='+' read -r -a model_list <<< "$model"
IFS='+' read -r -a language_list <<< "$languages"
for name in "${model_list[@]}"; do
    for language in python "${language_list[@]}"; do
        result_file="$output_root/$dataset_dir/$name/out/${language}_out.jsonl"
        if [[ ! -f "$result_file" ]]; then
            echo "缺少现有 uncertainty 逻辑需要的执行记录：$result_file" >&2
            exit 1
        fi
    done
done
if ! command -v "$python_bin" >/dev/null 2>&1; then
    echo "找不到 Python：$python_bin；请使用 PYTHON_BIN 指定解释器。" >&2
    exit 1
fi
"$python_bin" -c 'import sys; sys.exit("需要 Python 3.12 或更高版本。") if sys.version_info < (3, 12) else None'
exec "${command[@]}"

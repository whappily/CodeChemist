from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from evaluation.humanevalxeval.execution_output import check_correctness_output_cpp
from selection.common.cpp import CPP_TEST_HEADERS, cpptestsingen0, extract_fns_from_ast_cpp, translate_cpp_inputs
from utils.code_utils import extract_code
from utils.core_utils import logger
from utils.io_utils import read_jsonl, write_jsonl


_FAILED_OUTPUTS = {"failed", "timed out", ""}


def compute_scores(data):
    outputs = {idx: value for result in data for idx, value in result.items()}
    counts = Counter(value.strip() for value in outputs.values() if value.strip() not in _FAILED_OUTPUTS)
    consensus = counts.most_common(1)[0][0] if counts else None
    return {idx: int(value.strip() == consensus) for idx, value in outputs.items()}, outputs


def evaluate_cpp_outputs(cppitem, caseitem, tmp):
    task_id = cppitem["task_id"]
    directory = Path(tmp, str(task_id))
    directory.mkdir(parents=True, exist_ok=True)
    function_name, input_types, _ = extract_fns_from_ast_cpp(cppitem["prompt"])
    candidates = [extract_code(code) for code in cppitem["cppcode"]]
    with ThreadPoolExecutor(max_workers=20) as executor:
        for test_id, (cpp_input, python_input) in enumerate(translate_cpp_inputs(caseitem["inputs"], input_types)):
            main = CPP_TEST_HEADERS + cpptestsingen0(function_name, cpp_input)
            futures = []
            for code_id, candidate in enumerate(candidates):
                file = directory / f"test_{test_id}_{code_id}.cpp"
                file.write_text(f"{candidate}\n{main}", encoding="utf-8")
                futures.append(executor.submit(check_correctness_output_cpp, str(file), code_id, task_id, "cpp"))
            yield python_input, [future.result() for future in futures]


def bestofnitem(cppitem, caseitem, tmp0="./tmp"):
    scores = [0] * len(cppitem["cppcode"])
    outputs = [[] for _ in scores]
    inputs = []
    for python_input, results in evaluate_cpp_outputs(cppitem, caseitem, tmp0):
        inputs.append(python_input)
        votes, values = compute_scores(results)
        for code_id, score in votes.items():
            scores[code_id] += score
            outputs[code_id].append(values[code_id])
    best_index = scores.index(max(scores)) if scores else 0
    logger.info(f"{cppitem['task_id']}_cppvote:{best_index}")
    return {
        "task_id": cppitem["task_id"],
        "bestindex": best_index,
        "fnname": caseitem["fnname"],
        "inputs": inputs if scores else [],
        "outputs": outputs[best_index] if scores else [],
    }


def write_cpp_votes(argsmodel, testcasemodel, result_path, vote):
    result_path = Path(result_path)
    result_path.parent.mkdir(parents=True, exist_ok=True)
    finished = set()
    if result_path.is_file():
        finished = {item["task_id"] for item in read_jsonl(result_path, "task_id")}
    cases = {item["task_id"]: item for item in read_jsonl(testcasemodel["resultpath"], "task_id")}
    for item in read_jsonl(argsmodel["resultpath"], "task_id", exceptrange=finished):
        task_id = item["task_id"]
        if task_id in cases:
            write_jsonl(result_path, vote(item, cases[task_id]))


def bestofns(argsmodel, testcasemodel):
    write_cpp_votes(argsmodel, testcasemodel, testcasemodel["resultpathcpp"], bestofnitem)

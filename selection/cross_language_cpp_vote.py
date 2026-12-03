from collections import Counter

from selection.cross_language_cpp import _FAILED_OUTPUTS, evaluate_cpp_outputs, write_cpp_votes


def findmax(arrs):
    votes = Counter(value for value in arrs if value.strip() not in _FAILED_OUTPUTS and "Error" not in value)
    return votes.most_common(1)[0][0] if votes else ""


def bestofnitem(cppitem, caseitem, tmp="./tmp"):
    inputs, outputs = [], []
    for python_input, results in evaluate_cpp_outputs(cppitem, caseitem, tmp):
        inputs.append(python_input)
        outputs.append(findmax(value for result in results for value in result.values()))
    return {
        "task_id": cppitem["task_id"],
        "fnname": caseitem["fnname"],
        "inputs": inputs,
        "outputs": outputs,
    }


def bestofns(argsmodel, testcasemodel):
    result_path = testcasemodel["resultpath"].replace(".jsonl", "cpp.jsonl")
    write_cpp_votes(argsmodel, testcasemodel, result_path, bestofnitem)

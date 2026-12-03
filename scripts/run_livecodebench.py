import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from mmengine.config import Config

from evaluation import build_evaluation
from evaluation.Agnostics.python_o import testcodefn as run_python
from evaluation.livecodebench_runner import score_candidates
from models import build_model
from utils.core_utils import logger
from utils.io_utils import (
    LANGUAGE_NAME,
    decomopress,
    getdatasset,
    getmyargs,
    readparquetbatch_liv,
    write_jsonls,
)


def _config_path(name):
    return getmyargs({"argspath": "configs/ag_livecodebench_x.py", "name": name})


def _generated_inputs(text):
    try:
        cases = ast.literal_eval(text)
    except (SyntaxError, ValueError):
        return list(dict.fromkeys(decomopress(text)))
    if not isinstance(cases, list):
        return []
    return list(dict.fromkeys(
        case["input"] for case in cases
        if isinstance(case, dict) and isinstance(case.get("input"), str)
    ))


def pythonvote(argspath):
    args = Config.fromfile(argspath)
    result_path = Path(args.testcasemodel["resultpath"])
    result_path.parent.mkdir(parents=True, exist_ok=True)
    records = {}
    if result_path.is_file():
        records = {record["task_id"]: record for record in getdatasset(result_path, "task_id")}

    temperature = args.testcasemodel["temperature"][0]
    with ThreadPoolExecutor(max_workers=15) as executor:
        for attempt in range(5):
            complete = {task_id for task_id, item in records.items() if len(item["output"]) >= 15}
            args.testcasemodel["temperature"] = [temperature + 0.1 * attempt]
            batches = readparquetbatch_liv(args.pythonmodel["datapath"], 10, None, complete)
            model = build_model(args.testcasemodel)
            for batch in batches:
                changed = []
                for item in model.generate(batch, "gentests"):
                    task_id = item["task_id"]
                    inputs = _generated_inputs(item["pytests"])
                    if not inputs:
                        continue
                    directory = Path(args.pythonmodel["code_output_dir"], str(task_id))
                    candidates = [directory / f"{code_id}.py" for code_id in range(10)]
                    candidates = [candidate for candidate in candidates if candidate.is_file()]
                    record = records.setdefault(task_id, {"task_id": task_id, "input": [], "output": []})
                    if len(record["output"]) >= 15 or not candidates:
                        continue
                    previous_count = len(record["output"])
                    for input_text in inputs:
                        if input_text in record["input"]:
                            continue
                        votes = executor.map(lambda candidate: run_python(candidate, input_text), candidates)
                        counts = Counter(output for output in votes if output not in {"", "error0", "error1"})
                        if counts:
                            record["input"].append(input_text)
                            record["output"].append(counts.most_common(1)[0][0])
                        if len(record["output"]) >= 15:
                            break
                    if len(record["output"]) != previous_count:
                        changed.append(record)
                if changed:
                    write_jsonls(result_path, changed)


def stage1(name, language):
    argspath = _config_path(name)
    args = Config.fromfile(argspath)
    logger.add_file_handler(f"{args.output_dir}/stage1.log")
    model = build_model(getattr(args, f"{language}model"))
    for batch in readparquetbatch_liv(args.pythonmodel["datapath"], 10):
        model.generate(batch, LANGUAGE_NAME[language])
    if language == "python":
        pythonvote(argspath)


def stage1s(name1, language1):
    for language in language1.split("+"):
        for name in name1.split("+"):
            stage1(name, language)


def evaluationx(name, language):
    args = Config.fromfile(_config_path(name))
    logger.add_file_handler(f"{args.output_dir}/{language}_evaluations.log")
    model = getattr(args, f"{language}model")
    evaluation = build_evaluation(model.evaluation)
    for batch in readparquetbatch_liv(args.pythonmodel["datapath"], 10):
        evaluation.test(batch, f"{language}pass")


def selectOurx(name, language):
    args = Config.fromfile(_config_path(name))
    model = getattr(args, f"{language}model")
    result_path = Path(model["selectpath"])
    result_path.parent.mkdir(parents=True, exist_ok=True)
    finished = set()
    if result_path.is_file():
        finished = {item["task_id"] for item in getdatasset(result_path, "task_id")}
    test_cases = {
        item["task_id"]: item for item in getdatasset(args.testcasemodel["resultpath"], "task_id")
    }
    with ThreadPoolExecutor(max_workers=33) as executor:
        for task_id, item in test_cases.items():
            if task_id in finished:
                continue
            directory = Path(model["code_output_dir"], str(task_id))
            scores = score_candidates(executor, language, directory, task_id, item)
            write_jsonls(result_path, [{
                "task_id": task_id,
                f"{language}ours": scores.index(max(scores)),
                f"{language}_results": scores,
            }])


def main():
    commands = {"stage1": stage1, "stage1s": stage1s, "evaluationx": evaluationx, "selectOurx": selectOurx}
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=commands)
    parser.add_argument("model")
    parser.add_argument("language")
    args = parser.parse_args()
    commands[args.command](args.model, args.language)


if __name__ == "__main__":
    main()

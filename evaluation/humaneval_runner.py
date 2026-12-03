from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from utils.code_utils import process_test
from utils.core_utils import EVALUATION, logger
from utils.io_utils import LANGUAGE_NAME, getdatassetbatch, read_jsonl, write_jsonls
from utils.project_paths import output_path

from .humanevalxeval.execution import check_correctness


def evaluate_functional_correctness(
    codes0,
    testcodes,
    benchmark,
    language,
    task_id,
    tmp_dir0=None,
    n_workers=40,
):
    directory = Path(tmp_dir0 or output_path(), str(task_id))
    directory.mkdir(parents=True, exist_ok=True)
    if isinstance(testcodes, list):
        testcodes = "\n".join(testcodes)

    with ThreadPoolExecutor(max_workers=n_workers) as executor:
        futures = {}
        for code_id, code in enumerate(codes0):
            test = process_test(code, testcodes, language, code_id)
            if test is None:
                continue
            source = directory / f"Main_{code_id}{LANGUAGE_NAME[language]}"
            source.write_text(test, encoding="utf-8")
            futures[code_id] = executor.submit(
                check_correctness, str(source), code_id, task_id, language
            )
        results = [future.result()[code_id] for code_id, future in futures.items()]

    return [{"task_id": task_id, "result": results}] if results else []


@EVALUATION.register_module(name="humanevalx")
class Evalhumanevalx:
    def __init__(self, **args):
        self.args = args
        self.tmp_dir = Path(args["output_dir"], "evaluate", f"{args['language']}_tmp")

    def test(self):
        args = self.args
        result_path = Path(args["resultpath"])
        result_path.parent.mkdir(parents=True, exist_ok=True)
        logger.info(f"{args['benchmark']}:{args['language']} begin")
        finished = set()
        if result_path.is_file():
            finished = {int(item["task_id"]) for item in read_jsonl(result_path, "task_id")}
        for batch in getdatassetbatch(args["inputpath"], 40, "", None, finished):
            results = []
            for item in batch:
                test_code = item["tests"] if "tests" in item else item["test"]
                results.extend(evaluate_functional_correctness(
                    item[args["codename"]], test_code, args["benchmark"],
                    args["language"], item["task_id"], self.tmp_dir,
                ))
            if results:
                write_jsonls(result_path, results)
        logger.info(f"{args['language']} over")

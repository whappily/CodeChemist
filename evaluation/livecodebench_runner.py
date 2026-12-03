from concurrent.futures import ThreadPoolExecutor
from importlib import import_module
from pathlib import Path

from utils.core_utils import EVALUATION
from utils.io_utils import LANGUAGE_NAME, decompress_lcb_private_tests, getdatasset, write_jsonl


def score_candidates(executor, language, directory, task_id, test_cases):
    evaluate = import_module(f"evaluation.Agnostics.{language}").testcodefn
    futures = []
    for code_id in range(15):
        source = directory / f"{code_id}{LANGUAGE_NAME[language]}"
        if not source.is_file():
            futures.append(None)
            continue
        if language in {"cpp", "java"}:
            args = test_cases["input"], test_cases["output"], task_id, code_id, source
        else:
            args = task_id, code_id, source, test_cases
        futures.append(executor.submit(evaluate, *args))
    return [future.result()["result"] if future else 0 for future in futures]


@EVALUATION.register_module(name="livecodex")
class Livecodex:
    def __init__(self, **args):
        self.args = args
        self.result_path = Path(args["resultpath"])
        self.finished = set()
        if self.result_path.is_file():
            self.finished = {item["task_id"] for item in getdatasset(self.result_path, "task_id")}

    def test(self, batch, outname):
        self.result_path.parent.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(max_workers=33) as executor:
            for item in batch:
                task_id = item["question_id"]
                if task_id in self.finished:
                    continue
                test_cases = decompress_lcb_private_tests(item["private_test_cases"])
                directory = Path(self.args["inputpath"], str(task_id))
                scores = score_candidates(executor, self.args["language"], directory, task_id, test_cases)
                write_jsonl(self.result_path, {"task_id": task_id, outname: scores})
                self.finished.add(task_id)

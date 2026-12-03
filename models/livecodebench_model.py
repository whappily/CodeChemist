import asyncio
from collections import defaultdict
from pathlib import Path

from utils.code_utils import livecodefilter
from utils.core_utils import MOUDLE
from utils.io_utils import build_prompt

from .model_base import async_qwen, generate_responses, make_sampling_params


@MOUDLE.register_module(name="livecodex")
class VLLMModel:
    def __init__(self, **args):
        self.args = args
        self.sampling_params = make_sampling_params(args)
        self.get_prompt = build_prompt(args["prompt"])

    def generate(self, batch, outname):
        generate_code = "." in outname
        language = self.args["language"]
        tasks = []
        sample_count = sum(params["n"] for params in self.sampling_params)
        for item in batch:
            if generate_code:
                directory = Path(self.args["code_output_dir"], str(item["question_id"]))
                candidates = (directory / f"{code_id}{outname}" for code_id in range(sample_count))
                if sample_count and all(candidate.is_file() and candidate.stat().st_size for candidate in candidates):
                    continue
            prompt = self.get_prompt(item, language)
            tasks.extend(
                async_qwen(self.args["modelname"], prompt, params, item, language, livecodefilter)
                for params in self.sampling_params
            )

        results_by_task = defaultdict(list)
        finished = defaultdict(int)
        test_cases = []
        for result in asyncio.run(generate_responses(tasks)):
            if not result:
                continue
            task_id = result["task_id"]
            results_by_task[task_id].extend(result["results"])
            finished[task_id] += 1
            if finished[task_id] != len(self.sampling_params):
                continue
            outputs = results_by_task[task_id]
            if generate_code:
                directory = Path(self.args["code_output_dir"], str(task_id))
                directory.mkdir(parents=True, exist_ok=True)
                for code_id, output in enumerate(outputs):
                    if output:
                        (directory / f"{code_id}{outname}").write_text(output, encoding="utf-8")
            elif outputs:
                test_cases.append({"task_id": task_id, "pytests": outputs[0]})
        return test_cases

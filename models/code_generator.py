import asyncio
from collections import defaultdict
from pathlib import Path

from utils.code_utils import filterfnc
from utils.core_utils import MOUDLE
from utils.io_utils import build_prompt, write_jsonl

from .model_base import async_qwen, generate_responses, make_sampling_params


@MOUDLE.register_module(name="openai")
class VLLMModel:
    def __init__(self, **args):
        self.args = args
        self.sampling_params = make_sampling_params(args)

    def generate(self, batchitem, outname):
        get_prompt = build_prompt(self.args["prompt"])
        language = self.args["language"]
        tasks = []
        for item in batchitem:
            prompt = get_prompt(item, language)
            tasks.extend(
                async_qwen(self.args["modelname"], prompt, params, item, language, filterfnc)
                for params in self.sampling_params
            )

        completions = defaultdict(list)
        usage = defaultdict(list)
        for result in asyncio.run(generate_responses(tasks)):
            if result:
                completions[result["task_id"]].extend(result["results"])
                usage[result["task_id"]].append(result["usage"])

        generated_tests = []
        for item in batchitem:
            task_id = int(item["task_id"])
            values = completions.get(task_id)
            if not values:
                continue
            if "code" in outname:
                item[outname] = values
                item["usage"] = usage[task_id]
                result_path = Path(self.args["resultpath"])
                result_path.parent.mkdir(parents=True, exist_ok=True)
                write_jsonl(result_path, item)
                continue
            test = {
                "task_id": item["task_id"],
                "name": item["name"],
                "pytests": values[0],
                "usage": usage[task_id],
            }
            if self.args["benchmark"] == "multiple":
                test["example_test"] = item["example_test"]
            generated_tests.append(test)
        return generated_tests

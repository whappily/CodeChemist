import argparse
import asyncio
import base64
import importlib.util
import json
import pickle
import tempfile
import zlib
from pathlib import Path as path_utils
import sys

sys.path.insert(0, str(path_utils(__file__).resolve().parents[1]))
from utils.project_paths import output_path, project_path


def load_livecodebench_module(module_path: path_utils):
    spec = importlib.util.spec_from_file_location("livecodebench_x_module", module_path)
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot load module from {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def iter_code_files(code_path: path_utils) -> tuple[str, list[path_utils]]:
    if code_path.is_file():
        return code_path.parent.name, [code_path]
    if code_path.is_dir():
        files = sorted(code_path.glob("*.R"), key=lambda path: int(path.stem))
        return code_path.name, files
    raise FileNotFoundError(code_path)


def load_testcases(testcases_path: path_utils, task_id: str) -> list[dict[str, str]]:
    with testcases_path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("task_id") == task_id:
                return [
                    {"input": input_text, "output": str(output_text)}
                    for input_text, output_text in zip(row["inputs"], row["output"])
                ]
    raise ValueError(f"No testcase entry found for task_id={task_id}")


def compress_private_tests(test_cases: list[dict[str, str]]) -> str:
    payload = json.dumps(test_cases)
    return base64.b64encode(zlib.compress(pickle.dumps(payload))).decode("utf-8")


def write_generations(generations_path: path_utils, task_id: str, code_files: list[path_utils]) -> None:
    with generations_path.open("w", encoding="utf-8") as f:
        for code_file in code_files:
            row = {
                "question_id": task_id,
                "solution": code_file.read_text(encoding="utf-8"),
                "code_file": str(code_file),
            }
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


async def run_evaluation(args) -> None:
    module = load_livecodebench_module(args.module_path)
    task_id, code_files = iter_code_files(args.code_path)
    if not code_files:
        raise SystemExit(f"No .R files found under {args.code_path}")

    test_cases = load_testcases(args.testcases_path, task_id)
    private_test_cases = compress_private_tests(test_cases)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_dir_path = path_utils(tmp_dir)
        generations_path = tmp_dir_path / "generations.jsonl"
        write_generations(generations_path, task_id, code_files)

        fake_dataset = [{"question_id": task_id, "private_test_cases": private_test_cases}]
        original_load_dataset = module.datasets.load_dataset
        module.datasets.load_dataset = lambda *a, **k: fake_dataset
        try:
            await module.do_execute(
                container_name=args.container_name,
                timeout_seconds=args.timeout_seconds,
                generations_path=generations_path,
                executions_path=args.output_path,
                num_concurrent=args.num_concurrent,
            )
        finally:
            module.datasets.load_dataset = original_load_dataset


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--module-path",
        type=path_utils,
        default=path_utils(project_path("benchmarks", "ag_livecodebench_x", "livecodebench_x.py")),
    )
    parser.add_argument(
        "--code-path",
        type=path_utils,
        default=path_utils(output_path("livecodex_code", "Qwen2_5_32B", "r", "abc360_d")),
    )
    parser.add_argument(
        "--testcases-path",
        type=path_utils,
        default=path_utils(output_path("livecodex", "Qwen2_5_32B", "0H2Ltestcases.jsonl")),
    )
    parser.add_argument(
        "--container-name",
        type=str,
        default="ghcr.io/nuprl/agnostics:r",
    )
    parser.add_argument("--timeout-seconds", type=int, default=15)
    parser.add_argument("--num-concurrent", type=int, default=4)
    parser.add_argument(
        "--output-path",
        type=path_utils,
        default=path_utils(output_path("evaluliv_executions.jsonl")),
    )
    args = parser.parse_args()
    args.output_path.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(run_evaluation(args))


if __name__ == "__main__":
    main()

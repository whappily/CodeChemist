from utils.project_paths import project_path


def getmodelspath(Models):
    model_paths = {
        f"Qwen2_5_Coder_{size}_Instruct": project_path(
            "local_models", "Qwen", f"Qwen2.5-Coder-{label}B-Instruct"
        )
        for size, label in {
            "05B": "0.5", "0d5B": "0.5", "1d5B": "1.5",
            "3B": "3", "7B": "7", "14B": "14", "32B": "32",
        }.items()
    }
    model_paths.update({
        "Llama3d2_3B_Instruct": project_path("local_models", "Llama-3.2-3B-Instruct"),
        "Llama3d2_1B_Instruct": project_path("local_models", "Llama-3.2-1B-Instruct"),
    })
    return model_paths[Models]


def getsftmodelpath(Models):
    model_paths = {
        f"Qwen2_5_Coder_{size}_Instruct": project_path(
            "local_models", "sft", f"Qwen2.5-Coder-{label}B-Instruct"
        )
        for size, label in {
            "05B": "0.5", "0d5B": "0.5", "1d5B": "1.5",
            "3B": "3", "14B": "14",
        }.items()
    }
    return model_paths[Models]


def getdatasetpath(Datast):
    dataset_paths = {
        "mbpp": project_path("datasets", "multiple"),
        "multiple": project_path("datasets", "multiple"),
        "livecodex": project_path("datasets", "Ag-LiveCodeBench-X", "data", "*.parquet"),
        "humanevalx": project_path("datasets", "humaneval-x"),
        "humaneval": project_path("datasets", "humaneval", "humaneval-python.jsonl"),
        "livecode": project_path("datasets", "livebench", "code_generation_lite"),
    }
    return dataset_paths[Datast]

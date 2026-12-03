import json
from pathlib import Path

from utils.project_paths import output_path


class BenchmarkConfig:
    def __init__(self, config):
        self.modelname = config["name"]
        self.output_dir0 = output_path(self.benchmark, self.modelname)
        self.output_dir = config.get("self.output_dir", self.output_dir0)
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)

    def write_args(self, languages):
        config = {
            "output_dir": self.output_dir,
            "pythonmodel": self.gencode("python"),
            "testcasemodel": self.gentestcase(),
            **{f"{language}model": self.gencode(language) for language in languages},
        }
        path = Path(self.output_dir) / "args.json"
        with path.open("w", encoding="utf-8") as handle:
            json.dump(config, handle, indent=2)
        return str(path)

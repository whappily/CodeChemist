"""Locate resources relative to the checkout instead of a specific machine."""

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def project_path(*parts):
    return str(PROJECT_ROOT.joinpath(*parts))


def output_path(*parts):
    root = Path(os.environ.get("OUTPUT_ROOT", "../outputs")).expanduser()
    if not root.is_absolute():
        root = PROJECT_ROOT / root
    return str(root.joinpath(*parts).resolve())

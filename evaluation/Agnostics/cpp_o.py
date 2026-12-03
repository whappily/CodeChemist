from pathlib import Path
import subprocess

from evaluation.Agnostics.cpp import compile_snippet, test_snippet
from evaluation.Agnostics.runner import snippet_output


def testcodefn(snippet_cpp, in_str, timeout_s=10):
    source = Path(snippet_cpp)
    executable = source.with_suffix("")
    try:
        compiled, *_ = compile_snippet(source, executable)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if not compiled:
        return ""
    return snippet_output(
        lambda text, timeout: test_snippet(text, timeout, executable),
        in_str, timeout_s, errors=(Exception,),
    ) or ""

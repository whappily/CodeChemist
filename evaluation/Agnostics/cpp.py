from pathlib import Path
import subprocess

from evaluation.Agnostics.runner import run_snippet, score_cases


compile_timeout_s = 60

def compile_snippet(snippet_cpp,snippet_exe) -> tuple[bool, int, str, str]:
    """Compile a C++ code snippet.

    Returns:
        Tuple containing:
        - bool: True if compilation succeeded, False otherwise
        - int: Return code from compilation
        - str: stdout from compilation
        - str: stderr from compilation
    """
    compile_process = subprocess.run(
        ['/usr/bin/g++', '-O0', '-g0', '-pipe', '-std=c++17', '-o', str(snippet_exe), str(snippet_cpp)],
        capture_output=True,
        text=True,
        timeout=float(compile_timeout_s),
    )

    compile_success = compile_process.returncode == 0
    return compile_success, compile_process.returncode, compile_process.stdout, compile_process.stderr


def test_snippet(input_str: str, timeout_s: int, snippet_exe):
    return run_snippet([str(snippet_exe)], input_str, timeout_s)


def testcodefn(inputs, outputs, question_id, codeid, snippet_cpp, timeout_s=10):
    result = {"question_id": question_id, "code_id": codeid, "result": 0}
    source = Path(snippet_cpp)
    executable = source.with_suffix("")
    try:
        compiled, *_ = compile_snippet(source, executable)
    except (OSError, subprocess.TimeoutExpired):
        return result
    if compiled:
        result["result"] = score_cases(
            lambda text, timeout: test_snippet(text, timeout, executable),
            inputs, outputs, timeout_s, errors=(Exception,),
        )
    return result

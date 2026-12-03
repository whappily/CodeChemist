import subprocess


def run_snippet(command, input_text, timeout, **text_options):
    process = subprocess.run(
        command,
        input=input_text,
        timeout=float(timeout),
        text=True,
        capture_output=True,
        **text_options,
    )
    return process.returncode, process.stdout, process.stderr


def snippet_output(execute, input_text, timeout, errors=(subprocess.TimeoutExpired,)):
    try:
        returncode, stdout, _ = execute(input_text, timeout)
    except errors:
        return None
    return stdout.rstrip() if returncode == 0 else None


def score_cases(execute, inputs, outputs, timeout, **kwargs):
    if not inputs:
        return 0.0
    passed = sum(
        snippet_output(execute, input_text, timeout, **kwargs) == str(expected).rstrip()
        for input_text, expected in zip(inputs, outputs)
    )
    return round(passed / len(inputs), 4)

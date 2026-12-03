import json
import subprocess
from pathlib import path_utils

from evaluation.Agnostics.container_protocol import *


cwd = path_utils.cwd()


def test_snippet(snippet_code,input_str: str, timeout_s: int):
    process = subprocess.run(
        ['luajit', str(snippet_code)],
        input=input_str,
        text=True,
        errors='ignore',
        capture_output=True,
        timeout=float(timeout_s),
    )
    return process.returncode, process.stdout, process.stderr


def testcodefn(question_id, code_id, snippet_code, test_cases, timeout_s=7):
    inputs = test_cases["input"]
    outputs = test_cases["output"]


    snippet_code=path_utils(snippet_code)
    successsum=0
    res = None
    for in_str,expected_output in zip(inputs,outputs):
        try:
            exit_code, real_output, stderr = test_snippet(snippet_code,in_str, timeout_s)
        except subprocess.TimeoutExpired:
            continue
        if exit_code != 0:
            continue
        if real_output.rstrip() != str(expected_output).rstrip():
            continue
        res = res_success(stderr=stderr)
        if res['result']=='success':
            successsum+=1
    return {'task_id':question_id,'code_id':code_id,'result': round(successsum/len(inputs), 4)}

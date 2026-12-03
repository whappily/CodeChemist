import json
import subprocess
from pathlib import path_utils
import os
from evaluation.Agnostics.container_protocol import *


cwd = path_utils.cwd()



def test_snippet(input_str: str, timeout_s: int,snippet_f):
    process = subprocess.run(
        ['python3', str(snippet_f)],
        input=input_str,
        text=True,
        capture_output=True,
        timeout=float(timeout_s),
    )
    return process.returncode, process.stdout, process.stderr

# question_id,codeid,code,testcase
def testcodefn(question_id,codeid,snippet_f,test_cases,timeout_s=10):
    
    snippet_f=path_utils(snippet_f)
    inputs=test_cases['input']
    outputs=test_cases['output']
    # test_cases=decompress_lcb_private_tests(test_cases)
    res = None
    ress=[]
    successsum=0
    for in_str,expected_output in zip(inputs,outputs):
        # in_str = test_case['input']
        # expected_output = test_case['output']
        try:
            exit_code, real_output, stderr = test_snippet(in_str, timeout_s,snippet_f)
        except subprocess.TimeoutExpired:
            
            # res = res_fail_timeout()
            # print(res)
            # ress.append(res)
            continue

        if exit_code != 0:
            # res = res_fail_error(exit_code=exit_code, stderr=stderr)
            # print(res)
            continue

        if real_output.rstrip() != expected_output.rstrip():
            # res = res_fail_wrong_output(expected=expected_output, got=real_output, stderr=stderr)
            # print(res)
            continue

        res = res_success(stderr=stderr)
        if res['result']=='success':
            successsum+=1
    return {'id':question_id,'result':round(successsum/len(inputs), 4)}

import json
import subprocess
from pathlib import path_utils
from evaluation.Agnostics.container_protocol import *

cwd = path_utils.cwd()


def test_snippet(snippet_code,input_str: str, timeout_s: int):
    # Run the compiled Java class
    process = subprocess.run(
        ["java", str(snippet_code)],
        input=input_str,
        text=True,
        capture_output=True,
        timeout=float(timeout_s),
    )
    return process.returncode, process.stdout, process.stderr


# question_id,codeid,snippet_cpp,test_cases,timeout_s=5
def testcodefn(inputs,outputs,question_id,codeid,snippet_code,timeout_s=10):
    snippet_code=path_utils(snippet_code)
    res = None
    ress=[]
    successsum=0
    for in_str,expected_output in zip(inputs,outputs):
        try:
            exit_code, real_output, stderr = test_snippet(snippet_code,in_str, timeout_s)
        except subprocess.TimeoutExpired:
            # res = res_fail_timeout()
            # ress.append(res)
            continue
        except subprocess.CalledProcessError as e:
            # res = res_fail_other(details={
            #     "type": "subprocess.CalledProcessError",
            #     "exception": str(e),
            # })
            continue
        except Exception as e:
            # res = res_fail_other(details={
            #     "type": "Unknown Exception",
            #     "exception": str(e),
            # })
            continue

        if exit_code != 0:
            # Compile error or runtime error
            # res = res_fail_error(exit_code=exit_code, stderr=stderr)
            continue

        if real_output.rstrip() != str(expected_output).rstrip():
            # res = res_fail_wrong_output(expected=expected_output, got=real_output, stderr=stderr)
            continue
        res = res_success(stderr=stderr)
        if res['result']=='success':
            successsum+=1
    return {'question_id':question_id,'code_id':codeid,'result': round(successsum/len(inputs), 4)}
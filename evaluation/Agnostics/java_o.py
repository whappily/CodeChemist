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
def testcodefn(snippet_code,in_str,timeout_s=10):
    snippet_code=path_utils(snippet_code)
 

    real_output=''
    try:
        exit_code, real_output, stderr = test_snippet(snippet_code,in_str, timeout_s)
    except subprocess.TimeoutExpired:
        return ''
    except subprocess.CalledProcessError as e:
        return ''
    except Exception as e:
       return ''
    if exit_code != 0:
        return ''
    return real_output.rstrip()
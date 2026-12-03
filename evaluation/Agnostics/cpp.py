import json
import sys
import subprocess
from pathlib import path_utils

from evaluation.Agnostics.container_protocol import *


cwd = path_utils.cwd()
# snippet_f = cwd/'tmp/snippet.cpp'
# snippet_exe = path_utils('/tmp/snippet')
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

def test_snippet(input_str: str, timeout_s: int,snippet_exe) -> tuple[int, str, str]:
    """Test a C++ code snippet by running it. Assumes the code has already been compiled to `snippet_exe`.

    Args:
        input_str: Input to provide to the program's stdin
        timeout_s: Timeout in seconds for program execution

    Returns:
        Tuple containing:
        - int: Return code from compilation (if failed) or execution (if succeeded)
        - str: Program stdout (empty string if compilation failed)
        - str: Program stderr or compilation errors
    """

    # Then run the compiled executable
    process = subprocess.run(
        [str(snippet_exe)],
        input=input_str,
        text=True,
        capture_output=True,
        timeout=float(timeout_s),
    )
    return process.returncode, process.stdout, process.stderr



def testcodefn(inputs,outputs,question_id,codeid,snippet_cpp,timeout_s=10):
    # snippet_cpp =  cwd/f'tmp/cpp/{question_id}_{codeid}.cpp'
    
    
    outss={'question_id':question_id,'code_id':codeid}
    snippet_exe = path_utils(snippet_cpp.replace('.cpp',''))
    snippet_cpp=path_utils(snippet_cpp)

    successsum=0
    try:
        compile_success, compile_exit_code, compile_output, compile_stderr = compile_snippet(snippet_cpp,snippet_exe)
    except Exception as e:

        return {**outss,'result':0}

    if not compile_success:
        return {**outss,'result':0}
    
    for in_str,expected_output in zip(inputs,outputs):
        try:
            exit_code, real_output, stderr = test_snippet(in_str, timeout_s,snippet_exe)
        except subprocess.TimeoutExpired:
            # res = res_fail_timeout()
            continue
        except subprocess.CalledProcessError as e:
 
            continue
        except Exception as e:
            continue

        if exit_code == -9:  # SIGKILL from timeout
            # res = res_fail_timeout(stdout=real_output, stderr=stderr)
            continue
        elif exit_code != 0:
            continue

        if real_output.rstrip() != str(expected_output).rstrip():
            continue

        res = res_success(
            stderr=stderr,
        )
        if res['result']=='success':
            successsum+=1
    
    return {**outss,'result': round(successsum/len(inputs), 4)}

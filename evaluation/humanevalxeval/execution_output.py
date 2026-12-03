from utils.project_paths import project_path
from .execution_context import (
    TimeoutException, WriteOnlyStringIO, capture_python_output, chdir, create_tempdir,
    redirect_stdin, reliability_guard, swallow_io, time_limit,
)
import os
import gzip
import json
import platform
import subprocess
import multiprocessing
from typing import *
env = os.environ.copy()
env["LUA_PATH"] = project_path("datasets", "luaunit", "?.lua") + ";;"
def dicts_to_jsonl(data_list: list, filename: str, compress: bool = True) -> None:
    """
    Method saves list of dicts into jsonl file.
    :param data: (list) list of dicts to be stored,
    :param filename: (str) path to the output file. If suffix .jsonl is not given then methods appends
        .jsonl suffix into the file.
    :param compress: (bool) should file be compressed into a gzip archive?
    """
    sjsonl = '.jsonl'
    sgz = '.gz'
    # Check filename
    if not filename.endswith(sjsonl):
        filename = filename + sjsonl
    # Save data
    
    if compress:
        filename = filename + sgz
        with gzip.open(filename, 'w') as compressed:
            for ddict in data_list:
                jout = json.dumps(ddict) + '\n'
                jout = jout.encode('utf-8')
                compressed.write(jout)
    else:
        with open(filename, 'w') as out:
            for ddict in data_list:
                jout = json.dumps(ddict) + '\n'
                out.write(jout)








def check_correctness_output_lua(
        task_id: str,
        codeid,
        name: str,
        language_type: str,
        tmp_dir: str = None,
        name2=None,
        timeout: float = 10.0,):
        def unsafe_execute():
            try:
                r = subprocess.run(["luajit", str(name)],
                                   env=env,
                        capture_output=True,  # 捕获标准输出和标准错误
                            text=True,  # 将输出解码为字符串
                            timeout=10  # 设置超时时间（可选）
                        )
                exit_code=r.returncode
                real_output= r.stdout
                stderr=r.stderr
                if exit_code != 0:
                    # print(stderr)
                    result.append("failed")
                else:
                    result.append(real_output)
            except subprocess.TimeoutExpired:
                result.append("failed")
        manager = multiprocessing.Manager()
        result = manager.list()

        p = multiprocessing.Process(target=unsafe_execute)
        p.start()
        p.join(timeout=timeout + 1)
        if p.is_alive():
            p.kill()

        if not result:
            result.append("failed")
        return {codeid:result[0]}



def check_correctness_output_java(
        task_id: str,
        codeid,
        name: str,
        language_type: str,
        tmp_dir: str = None,
        name2=None,
        timeout: float = 10.0,):
        def unsafe_execute():
            import os
            import shutil
            res = "failed"
            compile_returncode = -1
            for _ in range(5):
                try:
                    # javac -cp evaluation/execution/javatuples-1.2.jar tmp/javavote/0_6/Main_0.java
                    compilation_result = subprocess.run(['javac', "-encoding", "UTF8",'-cp','evaluation/execution/javatuples-1.2.jar',name], timeout=10,
                                                        capture_output=True)
                    compile_returncode = compilation_result.returncode
                    break
                except subprocess.TimeoutExpired as e:
                    continue
            if compile_returncode != 0:
                res = "failed"
            else:
                exec_result = None
                try:
                    exec_result = subprocess.run(['java', '-ea','-cp', f'{tmp_dir}:evaluation/execution/javatuples-1.2.jar', name2], timeout=timeout, capture_output=True)
                    if exec_result.returncode == 0:
                        stdout_output = exec_result.stdout.decode('utf-8') 
                        res = stdout_output
                    elif exec_result.returncode == 1:
                        res='failed'
                        if "AssertionError" in exec_result.stderr.decode('unicode-escape'):
                            res = "failed"
                        else:
                            res = "failed"
                except subprocess.TimeoutExpired as e:
                    res = "failed"
                except BaseException as e:
                    res = "failed"
            result.append(res)
        manager = multiprocessing.Manager()
        result = manager.list()
        p = multiprocessing.Process(target=unsafe_execute)
        p.start()
        p.join(timeout=timeout + 1)
        if p.is_alive():
            p.kill()
        if not result:
            result.append("failed")
        return {codeid:result[0]}


def check_correctness_output_cpp(
        name:str,
        id,
        task_ids,
        language_type: str,
        timeout: float = 20.0,
) -> Dict:
    """
    Evaluates the functional correctness of a completion by running the test
    suite provided in the problem.
    """
    # if not os.path.exists(tmp_dir):
    #     os.makedirs(tmp_dir,exist_ok=True)
    def unsafe_execute():
        if "cpp" in language_type.lower():
            output_file=name.replace('.cpp','.out')
            # if 162== task_ids:
            compilation_result = subprocess.run(["/usr/bin/g++", "-std=c++17", f"{name}", "-lcrypto", "-lssl","-o",output_file],timeout=timeout,capture_output=True,text=True)
            # else:
            #     compilation_result = subprocess.run(["/usr/bin/g++", "-std=c++17", f"{name}","-o",output_file], timeout=timeout,capture_output=True)
            if compilation_result.returncode != 0:
                if compilation_result.stderr:
                    err = compilation_result.stderr
                else:
                    err = compilation_result.stdout.decode()
                # print(err)
                result.append("failed")
            else:
                try:
                    exec_result = None
                    with time_limit(timeout):
                        exec_result = subprocess.run([f"{output_file}"], timeout=timeout, capture_output=True)

                    if exec_result.returncode == 0:
                        # result.append("passed")
                        result.append(exec_result.stdout.decode() )
                       
                    else:
                        result.append("failed")
                except TimeoutException:
                    result.append("failed")
    manager = multiprocessing.Manager()
    result = manager.list()

    p = multiprocessing.Process(target=unsafe_execute)
    p.start()
    p.join(timeout=timeout + 1)
    if p.is_alive():
        p.kill()

    if not result:
        result.append("failed")
    # os.remove(name)
    # os.remove(output_file)
    if "cpp" in language_type.lower():
        return {id:result[0]}




def py_correctness_output(
    test_code: str,
    id,
    language_type: str,
    tmp_dir: str = None,
    timeout: float = 7.0,
) -> Dict:
    if tmp_dir is not None:
        os.makedirs(tmp_dir, exist_ok=True)
    output = capture_python_output(test_code, timeout) if "python" in language_type.lower() else ""
    return {"id": int(id), "result": output}

# [0].strip().split('\n')
# [0] == "passed"
    # return {
    #     "task_id"      : task_id,
    #     "completion_id": completion_id,
    #     "test_code"    : test_code,
    #     "prompt"       : sample["prompt"],
    #     "generation"   : sample["generation"],
    #     "result"       : result[0],
    #     "passed"       : result[0] == "passed",
    #     "finish"       : -1 if "finish" not in sample else sample["finish"],
    #     "file"         : "" if "file" not in sample else sample["file"],
    #     "output"       : [] if "output" not in sample else sample["output"],
    # }

# Copyright (c) OpenAI (https://openai.com)

# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:

# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.

# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
# ============================================================================

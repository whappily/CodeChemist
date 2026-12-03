from utils.project_paths import project_path
import io
import os
import signal
import random
import gzip
import json
import tempfile
import platform
import subprocess
import contextlib
import faulthandler
import multiprocessing
from typing import *
from ..safe_subprocess import run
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








# def check_correctness_output_rust(
#         task_id: str,
#         codeid,
#         name: str,
#         language_type: str,
#         tmp_dir: str = None,
#         name2=None,
#         timeout: float = 10.0,):
        
#     def unsafe_execute():
#         import os
#         import subprocess
#         import tempfile
#         RUST_DIR=tmp_dir
        
#         try:
#             # Run cargo check and capture output
#             cargo_check_cmd = ["cargo", "check", "--bin", file_prefix, "--message-format", "json"]
#             result_check = subprocess.run(
#                 cargo_check_cmd, 
#                 capture_output=True, 
#                 text=True, 
#                 cwd=RUST_DIR
#             )
            
#             compilation_output = result_check.stdout + result_check.stderr
            
            
#             # 0 means success
#             if result_check.returncode == 0:
#                 compilation_success = True
                
#                 # Execution pipeline
#                 cargo_test_cmd = ["cargo", "test", "--bin", file_prefix, "--message-format", "json"]
#                 result_test = subprocess.run(
#                     cargo_test_cmd,
#                     capture_output=True,
#                     text=True,
#                     cwd=RUST_DIR
#                 )
                
#                 execution_output = result_test.stdout 
#                 print(execution_output)
                
#                 if result_test.returncode == 0:
#                     result.append("passed")
#                 else:
#                     result.append("failed")
#             else:
#                 result.append(f"failed")
                
#         except Exception as e:
#             result.append(f"failed: unexpected error - {str(e)}")
        
        
                
#         manager = multiprocessing.Manager()
#         result = manager.list()

#         p = multiprocessing.Process(target=unsafe_execute)
#         p.start()
#         p.join(timeout=timeout + 1)
#         if p.is_alive():
#             p.kill()

#         if not result:
#             result.append("failed")
#         return {codeid:result[0]}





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
        test_code:str,
        id,
        language_type: str,
        tmp_dir: str = None,
        timeout: float = 7.0,
) -> Dict:
    """
    Evaluates the functional correctness of a completion by running the test
    suite provided in the problem.
    """
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir,exist_ok=True)

    def unsafe_execute(tmp_dir):
        if "python" in language_type.lower():
            with create_tempdir():
                # These system calls are needed when cleaning up tempdir.
                import os
                import shutil
                rmtree = shutil.rmtree
                rmdir = os.rmdir
                chdir = os.chdir
                # Disable functionalities that can make destructive changes to the test.
                reliability_guard()
                try:
                    exec_globals = {}
                    with swallow_io() as captured:
                        with time_limit(timeout):
                            exec(test_code, exec_globals)
                        result.append(captured.getvalue())
                except TimeoutException:
                    result.append("")
                except AssertionError as e:
                    result.append("")
                except BaseException as e:
                    result.append("")
                # Needed for cleaning up.
                shutil.rmtree = rmtree
                os.rmdir = rmdir
                os.chdir = chdir
    manager = multiprocessing.Manager()
    result = manager.list()
    p = multiprocessing.Process(target=unsafe_execute, args=(tmp_dir,))
    p.start()
    p.join(timeout=timeout + 1)
    if p.is_alive():
        p.kill()
    if not result:
        result.append("")
    return {'id':int(id),'result':result[0]}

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
@contextlib.contextmanager
def time_limit(seconds: float):
    def signal_handler(signum, frame):
        raise TimeoutException("Timed out!")

    signal.setitimer(signal.ITIMER_REAL, seconds)
    signal.signal(signal.SIGALRM, signal_handler)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


@contextlib.contextmanager
def swallow_io():
    stream = WriteOnlyStringIO()
    with contextlib.redirect_stdout(stream):
        with contextlib.redirect_stderr(stream):
            with redirect_stdin(stream):
                yield stream


@contextlib.contextmanager
def create_tempdir():
    with tempfile.TemporaryDirectory() as dirname:
        with chdir(dirname):
            yield dirname


class TimeoutException(Exception):
    pass


class WriteOnlyStringIO(io.StringIO):
    """ StringIO that throws an exception when it's read from """

    def read(self, *args, **kwargs):
        raise IOError

    def readline(self, *args, **kwargs):
        raise IOError

    def readlines(self, *args, **kwargs):
        raise IOError

    def readable(self, *args, **kwargs):
        """ Returns True if the IO object can be read. """
        return False


class redirect_stdin(contextlib._RedirectStream):  # type: ignore
    _stream = 'stdin'


@contextlib.contextmanager
def chdir(root):
    if root == ".":
        yield
        return
    cwd = os.getcwd()
    os.chdir(root)
    try:
        yield
    except BaseException as exc:
        raise exc
    finally:
        os.chdir(cwd)


def reliability_guard(maximum_memory_bytes: Optional[int] = None):
    """
    This disables various destructive functions and prevents the generated code
    from interfering with the test (e.g. fork bomb, killing other processes,
    removing filesystem files, etc.)

    WARNING
    This function is NOT a security sandbox. Untrusted code, including, model-
    generated code, should not be blindly executed outside of one. See the 
    Codex paper for more information about OpenAI's code sandbox, and proceed
    with caution.
    """

    if maximum_memory_bytes is not None:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (maximum_memory_bytes, maximum_memory_bytes))
        resource.setrlimit(resource.RLIMIT_DATA, (maximum_memory_bytes, maximum_memory_bytes))
        if not platform.uname().system == 'Darwin':
            resource.setrlimit(resource.RLIMIT_STACK, (maximum_memory_bytes, maximum_memory_bytes))

    faulthandler.disable()

    import builtins
    builtins.exit = None
    builtins.quit = None

    import os
    os.environ['OMP_NUM_THREADS'] = '1'

    os.kill = None
    os.system = None
    os.putenv = None
    os.remove = None
    os.removedirs = None
    os.rmdir = None
    os.fchdir = None
    os.setuid = None
    os.fork = None
    os.forkpty = None
    os.killpg = None
    os.rename = None
    os.renames = None
    os.truncate = None
    os.replace = None
    os.unlink = None
    os.fchmod = None
    os.fchown = None
    os.chmod = None
    os.chown = None
    os.chroot = None
    os.fchdir = None
    os.lchflags = None
    os.lchmod = None
    os.lchown = None
    os.getcwd = None
    os.chdir = None

    import shutil
    shutil.rmtree = None
    shutil.move = None
    shutil.chown = None

    import subprocess
    subprocess.Popen = None  # type: ignore

    __builtins__['help'] = None

    import sys
    sys.modules['ipdb'] = None
    sys.modules['joblib'] = None
    sys.modules['resource'] = None
    sys.modules['psutil'] = None
    sys.modules['tkinter'] = None

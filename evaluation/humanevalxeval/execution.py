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
from ..execution.eval_rust import eval_script
env = os.environ.copy()
env["LUA_PATH"] = project_path("datasets", "luaunit", "?.lua") + ";;"
# Lua modules are loaded from datasets/luaunit/ relative to the project.


def resolve_javatuples_jar():
    candidates = [
        os.path.join(os.getcwd(), "javatuples-1.2.jar"),
        os.path.join(os.path.dirname(__file__), "..", "execution", "javatuples-1.2.jar"),
        "/usr/multiple/javatuples-1.2.jar",
    ]
    for candidate in candidates:
        jar_path = os.path.abspath(candidate)
        if os.path.exists(jar_path):
            return jar_path
    return None



def  check_correctness_cpp(

        task_id: str,
        name: str,
        language_type: str,
        tmp_dir: str = None,
        code_id=None,
        timeout: float = 10.0,
        # completion_id: Optional[int] = None,
) -> Dict:
    """
    Evaluates the functional correctness of a completion by running the test
    suite provided in the problem.
    """

    def unsafe_execute(tmp_dir):
        random_id = random.uniform(1, 1000)
        if "cpp" in language_type.lower():
            import os
            import shutil
            output_file=name.replace('.cpp','.out')
            # if 162 == task_id:
            compilation_result = subprocess.run(["/usr/bin/g++", "-std=c++17", f"{name}", "-lcrypto", "-lssl","-o",output_file],timeout=timeout,capture_output=True,text=True)
            # else:
            #     compilation_result = subprocess.run(["/usr/bin/g++", "-std=c++17", f"{name}","-o",output_file], timeout=timeout,capture_output=True)
                # build_result = run(["g++", path, "-o", basename, "-std=c++17"])
            if compilation_result.returncode != 0:
                result.append("failed")
                # print(compilation_result.stderr)
            else:
                try:
                    exec_result = None
                    with time_limit(timeout):
                        exec_result = subprocess.run([f"{output_file}"], timeout=timeout, capture_output=True)
                    if exec_result.returncode == 0:
                        result.append("passed")
                    else:
                        result.append(f"failed")
                except:
                    result.append("failed")

            # shutil.rmtree(tmp_dir)
 
    manager = multiprocessing.Manager()
    result = manager.list()

    p = multiprocessing.Process(target=unsafe_execute, args=(tmp_dir,))
    p.start()
    p.join(timeout=timeout + 1)
    if p.is_alive():
        p.kill()

    if not result:
        result.append("failed")
    return {
        "code_id"      : code_id,
        "passed"       : result[0] == "passed"
        }





def  check_correctness(
        name: str,
        id:str,
        task_id: str,
        language_type: str,
        timeout: float = 10.0,
) -> Dict:
    """
    Evaluates the functional correctness of a completion by running the test
    suite provided in the problem.
    """

    def unsafe_execute():
        if "python" in language_type.lower():
            test_code=name
            with open(name, 'r') as file:
                test_code = file.read()
            with create_tempdir():
                # These system calls are needed when cleaning up tempdir.
                import shutil
                rmtree = shutil.rmtree
                rmdir = os.rmdir
                chdir = os.chdir

                # Disable functionalities that can make destructive changes to the test.
                reliability_guard()

                try:
                    exec_globals = {}
                    with swallow_io():
                        with time_limit(timeout):
                            exec(test_code, exec_globals)
                        result.append("passed")
                except TimeoutException:
                    # print("failed")
                    result.append("failed")
                except AssertionError as e:
                    # print("failed: AssertionError")
                    result.append(f"failed: AssertionError")
                except BaseException as e:
                    # print(f"failed: {e}")
                    result.append(f"failed: {e}")

                # Needed for cleaning up.
                shutil.rmtree = rmtree
                os.rmdir = rmdir
                os.chdir = chdir

        elif "cpp" in language_type.lower():
            import shutil
            output_file=name.replace('.cpp','.out')
            # if 162 == task_id:
            compilation_result = subprocess.run(["/usr/bin/g++", "-std=c++17", f"{name}", "-lcrypto", "-lssl","-o",output_file],timeout=timeout,capture_output=True,text=True)
            # else:
            #     compilation_result = subprocess.run(["/usr/bin/g++", "-std=c++17", f"{name}","-o",output_file], timeout=timeout,capture_output=True)
                # build_result = run(["g++", path, "-o", basename, "-std=c++17"])
            if compilation_result.returncode != 0:
                result.append("failed")
            else:
                try:
                    exec_result = None
                    with time_limit(timeout):
                        exec_result = subprocess.run([f"{output_file}"], timeout=timeout, capture_output=True)
                    if exec_result.returncode == 0:
                        result.append("passed")
                    else:
                        result.append(f"failed")
                except:
                    result.append("failed")

        elif "rust" in language_type.lower():  
           aa=eval_script(name,id)
           result.append(aa['passed'])
        elif "java" in language_type.lower():
            java_file = os.path.abspath(name)
            tmp_dir = os.path.dirname(java_file)
            name2 = os.path.splitext(os.path.basename(java_file))[0]
            assert tmp_dir is not None, "Java should be evaluated in a temporary dir."

            import shutil
            res = "failed: unknown error"
            compile_returncode = -1
            javatuples_jar = resolve_javatuples_jar()
            compile_classpath = [os.getcwd(), tmp_dir]
            if javatuples_jar:
                compile_classpath.append(javatuples_jar)
            runtime_classpath = [tmp_dir]
            if javatuples_jar:
                runtime_classpath.append(javatuples_jar)
            for _ in range(5):
                try:
                    compilation_result = subprocess.run(
                        ['javac', "-encoding", "UTF8", '-cp', os.pathsep.join(compile_classpath), java_file],
                        timeout=10,
                        capture_output=True,
                    )
                    compile_returncode = compilation_result.returncode
                    break
                except subprocess.TimeoutExpired as e:
                    continue
            if compile_returncode != 0:
                res = "failed: compilation error"
            else:
                exec_result = None
                try:
                    exec_result = subprocess.run(
                        ['java', '-ea', '-cp', os.pathsep.join(runtime_classpath), name2],
                        timeout=timeout,
                        capture_output=True,
                    )
                    if exec_result.returncode == 0:
                        res = "passed"
                    elif exec_result.returncode == 1:
                        if "AssertionError" in exec_result.stderr.decode('unicode-escape'):
                            res = "failed: wrong answer"
                        else:
                            res = f"failed: {exec_result.stderr.decode()}"
                except subprocess.TimeoutExpired as e:
                    res = "time out"
                except BaseException as e:
                    res = f"failed: {e}"
            result.append(res)
        
        elif "lua" in language_type.lower():
            
            try:
                r = subprocess.run(["luajit", str(name)],
                                    env=env,
                        capture_output=True,  # 捕获标准输出和标准错误
                            text=True,  # 将输出解码为字符串
                            timeout=10  # 设置超时时间（可选）
                        )
                exit_code=r.returncode
                real_output= r.stdout
                if exit_code != 0:
                    result.append("failed")
                else:
                    result.append('passed')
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
    return {id: result[0] == "passed"}
















# {
#         "task_id"      : task_id,
#         # "completion_id": completion_id,
#         # "test_code"    : sample["test_code"],
#         # "prompt"       : sample["prompt"],
#         # "generation"   : sample["generation"],
#         "result"       : result[0],
#         "passed"       : result[0] == "passed",
#         # "finish"       : -1 if "finish" not in sample else sample["finish"],
#         # "file"         : "" if "file" not in sample else sample["file"],
#         # "output"       : [] if "output" not in sample else sample["output"],
#     }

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
                yield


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

from utils.project_paths import project_path
from .execution_output import dicts_to_jsonl
from .execution_context import (
    TimeoutException, WriteOnlyStringIO, chdir, create_tempdir,
    redirect_stdin, reliability_guard, swallow_io, time_limit,
)
import os
import platform
import subprocess
import multiprocessing
from typing import *
env = os.environ.copy()
# Lua modules are loaded from datasets/luaunit/ relative to the project.
env["LUA_PATH"] = project_path("datasets", "luaunit", "?.lua") + ";;"
def check_correctness_output_lua(
        name:str,
        id,
        task_ids,
        timeout: float = 20.0):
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
                    result.append(stderr)
                else:
                    result.append('passed')
            except subprocess.TimeoutExpired:
                result.append("Timeout")
        manager = multiprocessing.Manager()
        result = manager.list()

        p = multiprocessing.Process(target=unsafe_execute)
        p.start()
        p.join(timeout=timeout + 1)
        if p.is_alive():
            p.kill()

        if not result:
            result.append("failed")
        return {id:result[0]}



def check_correctness_output_java(
        name:str,
        id,
        task_ids,
        timeout: float = 20.0,
        ):
    
        tmp_dir=name.split('Main_')[0]
        name2='Main_'+name.split('Main_')[1]
        name2=name2.replace('.java','')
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
                err = compilation_result.stderr.decode()
            else:
                exec_result = None
                try:
                    exec_result = subprocess.run(['java', '-ea','-cp', f'{tmp_dir}:evaluation/execution/javatuples-1.2.jar', name2], timeout=timeout, capture_output=True)
                    if exec_result.returncode == 0:
                        err="passed"
                    elif exec_result.returncode == 1:
                        err = exec_result.stderr.decode('unicode-escape')
                except subprocess.TimeoutExpired as e:
                    err = "Timeout"
                except BaseException as e:
                    err = "BaseException"
            result.append(err)
        manager = multiprocessing.Manager()
        result = manager.list()
        p = multiprocessing.Process(target=unsafe_execute)
        p.start()
        p.join(timeout=timeout + 1)
        if p.is_alive():
            p.kill()
        if not result:
            result.append("failed")
        return {id:result[0]}


def check_correctness_output_cpp(
        name:str,
        id,
        task_ids=None,
        timeout: float = 20.0,
) -> Dict:
    """
    Evaluates the functional correctness of a completion by running the test
    suite provided in the problem.
    """
    def unsafe_execute():
        output_file=name.replace('.cpp','.out')
        # if 162== task_ids:
        #     compilation_result = subprocess.run(["/usr/bin/g++", "-std=c++17", f"{name}", "-lcrypto", "-lssl","-o",output_file],timeout=timeout,capture_output=True,text=True)
        # else:
        compilation_result = subprocess.run(["/usr/bin/g++", "-std=c++17", f"{name}", "-lboost_system","-o",output_file],timeout=timeout,capture_output=True)
            # compilation_result = subprocess.run(["/usr/bin/g++", "-std=c++17", f"{name}","-o",output_file], timeout=timeout,capture_output=True)
        if compilation_result.returncode != 0:
            if compilation_result.stderr:
                err = compilation_result.stderr.decode()
            else:
                err = compilation_result.stdout.decode()
        else:
            try:
                exec_result = None
                with time_limit(timeout):
                    exec_result = subprocess.run([f"{output_file}"], timeout=timeout, capture_output=True)

                if exec_result.returncode == 0:
                    # result.append("passed")
                    err="passed"
                    
                else:
                    if exec_result.stderr:
                        try:
                            err = exec_result.stderr.decode()
                        except:
                            err = exec_result.stderr
                    else:
                        try:
                            err = exec_result.stdout.decode()
                        except:
                            err = exec_result.stdout
            except TimeoutException:
                err="Timeout"
        result.append(err)
    manager = multiprocessing.Manager()
    result = manager.list()

    p = multiprocessing.Process(target=unsafe_execute)
    p.start()
    p.join(timeout=timeout + 1)
    if p.is_alive():
        p.kill()
    if result:
        return {id:result[0]}
    else:
        return {id:''}


def check_correctness_stderr(
        language,
        name:str,
        id,
        task_ids,
        timeout: float = 20.0,
) -> Dict:
    
    return globals()[f'check_correctness_output_{language}'](name,id,task_ids,timeout)
    
    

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
    return {'id':id,'result':result[0]}

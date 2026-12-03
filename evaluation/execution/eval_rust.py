import os
import subprocess
from pathlib import path_utils

from .generic_eval import main

LANG_NAME = "Rust"
LANG_EXT = ".rs"

# codeid,testid







def eval_script(strpath,id):
    path=path_utils(strpath)
    basename = ".".join(str(path).split(".")[:-1])
    status=''
    try:
        build = subprocess.run(
            ["rustc", path, "-o", basename], capture_output=True, timeout=15
        )
    except subprocess.TimeoutExpired as exc:
        return {
                'id':id,
                "passed": False,
                "stdout": "",
            }
        

    output = None
    if build.returncode != 0:
        # Well, it's a compile error. May be a type error or
        # something. But, why break the set convention

        output = build
    else:
        try:
            # Assumes exit-code 0 is all okay
            output = subprocess.run([basename], capture_output=True, timeout=5)
            returncode = output.returncode
            if output.returncode == 0:
                status = "OK"
            else:
                # Well, it's a panic
                status = "Exception"
        except subprocess.TimeoutExpired as exc:
            status = "Timeout"
            output = exc
        os.remove(basename)
    if status == "OK":
        result="passed"
    else:
         result="failed"
    return {
        'id':id,
        "passed": result,
    }




def eval_script_out(strpath,expectout,id):
    path=path_utils(strpath)
    basename = ".".join(str(path).split(".")[:-1])

    try:
        build = subprocess.run(
            ["rustc", path, "-o", basename], capture_output=True, timeout=15
        )
    except subprocess.TimeoutExpired as exc:
        return {
            'id':id,
            "passed": False,
            "stdout": "",
        }
        
    status = None
    returncode = -1
    output = None
    if build.returncode != 0:
        # Well, it's a compile error. May be a type error or
        # something. But, why break the set convention
        status = "SyntaxError"
        returncode = build.returncode
        output = build
    else:
        try:
            # Assumes exit-code 0 is all okay
            output = subprocess.run([basename], capture_output=True, timeout=5)
            returncode = output.returncode
            if output.returncode == 0:
                status = "OK"
            else:
                # Well, it's a panic
                status = "Exception"
        except subprocess.TimeoutExpired as exc:
            status = "Timeout"
            output = exc
        os.remove(basename)
    
    stdout=output.stdout.decode("utf-8") if output.stdout is not None else None
    result=False
    if stdout!=None:
        stdout=stdout.replace(' ','').replace('"','').split('\n')
        expectout=expectout.replace(' ','').replace(',','\n').split('\n')
        if len(stdout)==len(expectout):
            for i in range(0,len(stdout)):
                try:
                    if abs(float(stdout[i])-float(expectout[i]))<=1e-4:
                        stdout[i]=expectout[i]
                except:
                    pass
        stdout=' '.join(stdout)
        expectout=' '.join(expectout)
        if stdout==expectout:
            result=True
            stdout=None
        else:
            result=False
    return {
        'id':id,
        "passed": result,
        "stdout": "" if stdout is None else stdout,
        # "stderr": "" if output.stderr is None else output.stderr.decode("utf-8"),
    }
















# stdout "helloworld" "hellouniverse" 
# expectout helloworld hellouniverse 

# if __name__ == "__main__":
#     main(eval_script, LANG_NAME, LANG_EXT)

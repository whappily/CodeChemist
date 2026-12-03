import json
import subprocess
from pathlib import path_utils
import re
from evaluation.Agnostics.container_protocol import *


cwd = path_utils.cwd()



def test_snippet(input_str: str, snippet_f,timeout_s: int):
    process = subprocess.run(
        ['python3', str(snippet_f)],
        input=input_str,
        text=True,
        capture_output=True,
        timeout=float(timeout_s),
    )
    return process.returncode, process.stdout, process.stderr





def testcodefn(snippet_f,in_str,timeout_s=10):
    real_output=''
    try:
        exit_code, real_output, stderr = test_snippet(in_str, snippet_f,timeout_s)
    except subprocess.TimeoutExpired:
        return ''
    if exit_code != 0:
        return ''
    return real_output.rstrip()
    







# def testcodefn(question_id,codeid,snippet_f,test_cases,timeout_s=10):
#     # base0=cwd/f'tmp/python/{question_id}'
#     # base0.mkdir(parents=True, exist_ok=True)
#     # snippet_f = cwd/f'tmp/python/{question_id}/{codeid}.py'
    
#     # snippet_f.write_text(code)
#     test_caseout=[]
#     in_strs=[]
#     out_strs=[]
#     ress=[]
#     for index,in_str in enumerate(test_cases):
#         real_output=''
#         try:
#             exit_code, real_output, stderr = test_snippet(in_str, snippet_f,timeout_s)
#         except subprocess.TimeoutExpired:
#             # res = res_fail_timeout()
#             # print(res)
#             # ress.append({'input':in_str,'real_output':'error'})
#             out_strs.append('')
#             continue
#         if exit_code != 0:
#             # res = res_fail_error(exit_code=exit_code, stderr=stderr)
#             # print(res)
#             # ress.append({'input':in_str,'real_output':'error'})
#             out_strs.append('')
#             continue
#         outputs=real_output.rstrip()
        
#         # if outputs!="":
#         out_strs.append(outputs)
#             # ress.append({'id':question_id,'input':in_str,'real_output':outputs})
#     return {'id':question_id,'output0':out_strs}

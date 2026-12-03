from selection.common.java import pytest2java
from utils.code_utils import javacodefilt
from benchmarks.multipl_e.translators.java import Translator
from benchmarks.multipl_e.translators.generic import translate_tests
import ast
import re
import os
import re
import io, contextlib
from typing import *
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from evaluation.humanevalxeval.execution import check_correctness
from utils.core_utils import logger, IMPORT_HELPER
from selection.common.python import genpytest



def argsgen(java_testcode,tmp,task_id,codeid,testid):
    tmp_dir = os.path.join(tmp, f"{task_id}_{codeid}")
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir,exist_ok=True)
    name=os.path.join(tmp_dir,f'Main_{testid}.java')
    open(name, 'w').write(java_testcode)
    args = (name, codeid, task_id, 'java', 7)
    return args


def bestofnitem(item,caseitem,tmp):
    Ptests=caseitem['Greedinputs']
    pyoutputs=caseitem['Greedoutputs']
    bestresult=[]
    lastresults = defaultdict(list)
    py_prompt='def '+caseitem['pyprompt'].split('def ',1)[1]
    javatestpy=None
    if 'Ours_pub' in tmp:
        pytestex=caseitem['example_test']
        pytestex=pytestex.rsplit('check',1)[0]
        javatestpy=pytest2java(pytestex,py_prompt)
    del caseitem
    task_id = item["task_id"]
    futures=[]
    def submit_tasks(executor):
        futures=[]
        for codeid, javacode in enumerate(item['javacode']):
            javacode=javacodefilt(javacode)
            javacode=javacode.replace('class Problem','class Main_0')
            # if javatestpy:
            #     print('-------------+publiccase')
            #     java_testcode=javacode+"\n"+javatestpy
            #     args=argsgen(java_testcode,tmp+'/vote',task_id,codeid,0)
            #     future = executor.submit(check_correctness, *args)
            #     result = future.result()
            #     if not result['passed']:
            #         continue
                
            
            for testid, (ins, ous) in enumerate(zip(Ptests, pyoutputs),start=1):
                javacode=javacode.replace(f'class Main_{testid-1}',f'class Main_{testid}')
                pytest=genpytest(ins,ous)
                javatest=pytest2java(pytest,py_prompt)
                if javatest==None:
                    continue
                java_testcode=javacode+"\n"+javatest
                args=argsgen(java_testcode,tmp,task_id,codeid,testid)
               
                future = executor.submit(check_correctness, *args)
                futures.append(future)
            if len(futures)>30:
                yield futures
                futures=[]
        if futures:
            yield futures
            
    with ThreadPoolExecutor(max_workers=5) as executor:
        for futures in submit_tasks(executor):
            for future in futures:
                result = future.result()
                for code_id, passed in result.items():
                    lastresults[code_id].append(passed)
                

    for key, result in lastresults.items():
        bestresult.append({key:sum(result)/len(result)})
    bestresult=sorted(bestresult, key=lambda d: int(next(iter(d.keys()))))
    try:
        max_entry= max(bestresult, key=lambda x: list(x.values())[0])
        max_key = list(max_entry.keys())[0]
    except:
        max_key=0
    
    logger.info(f"{item['task_id']},'max_key:{max_key}")
    del lastresults
    return int(max_key),bestresult


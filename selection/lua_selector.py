from benchmarks.multipl_e.translators.lua import Translator
from typing import *
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from evaluation.humanevalxeval.execution import check_correctness
# from .utils import IMPORT_HELPER, read_dataset, stream_jsonl_all, estimate_pass_at_k
from utils.code_utils import extract_code
from utils.core_utils import logger
from selection.common.base import genpytest
from selection.common.lua import pytest2lua
translator=Translator()
import os

def bestofnitem(item,caseitem,tmp):
    Ptests=caseitem['Greedinputs']
    pyoutputs=caseitem['Greedoutputs']
    bestresult=[]
    lastresults = defaultdict(list)
    py_prompt='def '+caseitem['pyprompt'].split('def ',1)[1]
    del caseitem
    task_id = item["task_id"]
    def genwork(testcode,javatest,task_id,codeid,testid):
        testcode=testcode.split('print')[0]
        testcode=testcode+'\n'+javatest
        tmp_dir = os.path.join(tmp, f"{task_id}_{codeid}")
        if not os.path.exists(tmp_dir):
            os.makedirs(tmp_dir,exist_ok=True)
        name=os.path.join(tmp_dir,f'Main_{testid}.lua')
        open(name, 'w').write(testcode)
        args = (name, codeid, task_id, 'lua')
        return args
    
    def submit_tasks(executor):
        futures=[]

        for codeid, testcode in enumerate(item['luacode']):
            testcode=extract_code(testcode)
            for testid, (ins, ous) in enumerate(zip(Ptests, pyoutputs),start=1):
                pytest=genpytest(ins,ous)
                if pytest==None:
                    continue
                javatest=pytest2lua(pytest,py_prompt)
                if javatest==None:
                    continue
                args=genwork(testcode,javatest,task_id,codeid,testid)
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
    logger.info(f"{item['task_id']},'bestindex:{max_key}")

    return int(max_key),bestresult

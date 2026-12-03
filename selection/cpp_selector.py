from selection.common.base import genpytest
from selection.common.cpp import genwork, pytest2cpp
from evaluation.humanevalxeval.execution import check_correctness_cpp
from utils.core_utils import logger,IMPORT_HELPER
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from utils.code_utils import extract_code




def bestofnitem(cppitem,caseitem,tmp):
    
    Ptests=caseitem['Greedinputs']
    pyoutputs=caseitem['Greedoutputs']
    py_prompt='def '+caseitem['pyprompt'].split('def ',1)[1]
    
    bestresult=[]
    lastresults = defaultdict(list)
    if 'Ours_pub' in tmp:
         pcppcase=caseitem['cppexample_test']
    del caseitem
   
    task_id = cppitem['task_id']
    def submit_tasks(executor):
        futures=[]
        for codeid, cppcode in enumerate(cppitem['cppcode']):
            if 'Ours_pub' in tmp:
                print('Ours_pub')
            cppcode=extract_code(cppcode)
            codes=cppcode.rstrip(' \n}')
            test_set_up =''
            for s in IMPORT_HELPER["cpp"]:
                if s not in codes:
                    test_set_up += s + "\n"
            cppcode=test_set_up+codes
            for testid, (ins, ous) in enumerate(zip(Ptests, pyoutputs)):  
                pytest=genpytest(ins,ous)
                javatest=pytest2cpp(pytest,py_prompt)
                if javatest==None:
                    continue

                args=genwork(cppcode,javatest,task_id,codeid,testid,tmp)
                future = executor.submit(check_correctness_cpp, *args)
                futures.append(future)
        return futures
                
            
    with ThreadPoolExecutor(max_workers=15) as executor:
        for future in submit_tasks(executor):
            result = future.result()
            lastresults[result["code_id"]].append(result["passed"]) 
        
    for key, result in lastresults.items():
        bestresult.append({key:sum(result)/len(result)})
    bestresult=sorted(bestresult, key=lambda d: int(next(iter(d.keys()))))
    try:
        max_entry= max(bestresult, key=lambda x: list(x.values())[0])
        max_key = list(max_entry.keys())[0]
    except:
        max_key=0
    
    logger.info(f"{cppitem['task_id']}  max_key:{max_key}")
    logger.info(f"bestresult:{bestresult}")

    return int(max_key),bestresult
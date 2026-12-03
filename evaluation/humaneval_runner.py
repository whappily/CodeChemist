from utils.project_paths import output_path

from typing import *
from utils.core_utils import EVALUATION,logger
from utils.io_utils import  getdatassetbatch,read_jsonl,write_jsonls
import os
from typing import *
from collections import defaultdict
import gc
from concurrent.futures import ThreadPoolExecutor
from .humaneval_runnereval.execution import check_correctness
from utils.io_utils import LANGUAGE_NAME
from utils.code_utils import process_test






def evaluate_functional_correctness(
    codes0,
    testcodes,
    benchmark,
    language,
    task_id,
    tmp_dir0: str = None,
    n_workers: int = 40,
):
    tmp_dir0 = output_path() if tmp_dir0 is None else tmp_dir0
    with ThreadPoolExecutor(max_workers=n_workers) as executor:
        futures = []
        results = defaultdict(list)
        for codeid,codes in enumerate(codes0):
            testcode=process_test(codes, testcodes, language,codeid)
            # ditem["test_code"] = process_test(ditem, codes, dataset_type, language_type, generation_mode=gen_mode,codeid=codeid)
            if testcode is None:
                continue
            tmp_dir = os.path.join(tmp_dir0, f"{task_id}")
            os.makedirs(tmp_dir,exist_ok=True)
            
            name=os.path.join(tmp_dir,f'Main_{codeid}{LANGUAGE_NAME[language]}')
            # if not os.path.exists(name):
            open(name, 'w').write(testcode)
            args=(task_id,name,language,tmp_dir,f'Main_{codeid}')
            future = executor.submit(check_correctness, *args)
            futures.append(future)
            
        for future in futures:
            result = future.result()
            results[result["task_id"]].append(result["passed"])
    
    outdics=[]
    for key, result in results.items():
        passed = [r for r in result]
        outdics.append({'task_id':key,'result':passed})
        # write_jsonl(resultpath,)
    del result
    del futures
    gc.collect()
    return outdics



@EVALUATION.register_module(name='humanevalx')
class Evalhumanevalx:
    def __init__(self,**args):
        self.args=args
        logger.info(args['resultpath'])
        self.tmp_dir=args['output_dir']+'/evaluate/'+f'/{args['language']}_tmp'
        

    def test(self):
        
        resultpath=self.args['resultpath']
        language=self.args['language']
        logger.info(f'{self.args['benchmark']}:{language} begin')
        codename=self.args['codename']
        havas=[]

        items=read_jsonl(resultpath,'task_id')
        for item in items:
            havas.append(int(item['task_id']))
        logger.info(havas)
        resultbatch= getdatassetbatch(self.args['inputpath'], 40,'task_id',None,havas)
        
        for rbatch in resultbatch:
            outdics=evaluate_functional_correctness(rbatch,resultpath,codename,self.tmp_dir,language_type=language,dataset_type=self.args['benchmark'])
            del rbatch
            write_jsonls(resultpath,outdics)
        logger.info(f'{language} over')
        del resultbatch
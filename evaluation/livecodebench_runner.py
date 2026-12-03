from typing import *
from utils.core_utils import EVALUATION,write_jsonl,import_funs_from_path
from utils.io_utils import LANGUAGE_NAME,getdatasset,decompress_lcb_private_tests
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from tqdm.auto import tqdm
from pathlib import path_utils
import os
import resource    
    
@EVALUATION.register_module(name='livecodex')
class Livecodex:
    def __init__(self,**args):
        self.args=args
        self.havegenss=[]
       
        if os.path.isfile(self.args['resultpath']):
            havegens=getdatasset(self.args['resultpath'],'task_id')   
            for havegen in havegens:
                self.havegenss.append(havegen['task_id'])
        print(self.havegenss)
        # self.args['language']
        self.testcodefn=import_funs_from_path(f'evaluation/Agnostics/{self.args['language']}.py','testcodefn')

    def test(self,batch,outname):     
        with ThreadPoolExecutor(max_workers=33
                ) as executor:
            futures=[]
            for item in batch:
                test_cases=decompress_lcb_private_tests(item['private_test_cases'])
                if item['question_id'] in self.havegenss:
                    continue
                for codeid in range(0,15):
                    snippet_f=f'{self.args['inputpath']}/{item['question_id']}/{codeid}{LANGUAGE_NAME[self.args['language']]}'
                    if not os.path.isfile(snippet_f):
                        snippet_f0=path_utils(snippet_f)
                        snippet_f0.write_text('')
                        print(snippet_f)
                    args1=(item['question_id'],codeid,snippet_f,test_cases)
                    future = executor.submit(self.testcodefn, *args1)
                    futures.append(future)
            results = defaultdict(list)
            for index,future in enumerate(tqdm(futures,total=len(futures))):
                result = future.result()
                results[result["task_id"]].append(result["result"])
                if len(results[result["task_id"]])==15:
                    assert not (index+1) % 15
                    write_jsonl(self.args['resultpath'],{'task_id':result["task_id"],outname:results[result["task_id"]]})
                    del results[result["task_id"]]
        assert not len(results)
            

        
     
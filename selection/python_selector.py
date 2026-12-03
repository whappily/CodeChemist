from benchmarks.multipl_e.translators.lua import Translator
from benchmarks.multipl_e.translators.generic import translate_tests
import ast
import re
import os
import re
from typing import *
from tqdm.auto import tqdm
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from utils.core_utils import logger, write_jsonls,write_jsonl
from utils.io_utils import read_jsonl,read_jsonl_batch
from mmengine.config import Config
from selection.bases.python import PtestProcess,testcode,extract_backtick_contents,extract_arguments_from_ast
from evaluation.humaneval_runnereval.execution_output import py_correctness_output
from models import build_model
from collections import Counter
import numpy as np
from pathlib import path_utils

def PtestProcess_mbpp(item):
    text=item['pytests']
    Ptests=extract_backtick_contents(text)
    if Ptests==[]:
        matches = re.findall(r':(.*?)\n', text, re.DOTALL)  # re.DOTALL 让 . 匹配包括换行符在内的所有字符
        Ptests = [match.strip() for match in matches]
    Ptestss=[]
    for pte in Ptests:
        if len(pte)<400:
            Ptestss.append(extract_arguments_from_ast(pte))  #提取参数
    test_cases = list(set(Ptestss))
    
    pyfns=item['name'].split('_',2)[2]
    return  test_cases,pyfns



def findmax(arr):
    data = np.array(arr)  # 避免不规则时报错
    results = []
    for col in data.T:  # 遍历每一列
        filtered = [x for x in col if 'Error' not in x]
        if filtered==[]:  # 避免整列都是空
            results.append('')
            continue
        most_common_char = Counter(filtered).most_common(1)[0][0]
        results.append(most_common_char)
    return results


def testcaseval(args,batchpy,batchtest):
    def gentest(lastpyoutputs,Ptests):
        outs=[]
        ins=[]
        otype=''
        for ous in lastpyoutputs:
            if "<+>" in ous:
                ous=ous.split('<+>')
            elif "<str>" in ous:
                ous=ous.split('<str>')
                otype='<str>'
            if len(ous)==2:
                try:
                    index=int(ous[0])
                    output=otype+ous[1]
                except:
                    continue
            else:
                continue
            if output.strip("'") in ['Error',None] or output.strip('"')=='Error' or output=='':
                continue
            
            if Ptests[index] not in [""]:
                outs.append(output)
                ins.append(Ptests[index])
            else:
                continue
        return ins,outs
        
    
    with ThreadPoolExecutor(max_workers=15) as executor:
        futures=[]
        for item0,testitem in zip(batchpy,batchtest):
            assert item0['task_id']==testitem['task_id']
            item={**item0,**testitem}
            if args.testcasemodel.benchmark=='multiple':
                Ptests,pyfns=PtestProcess(item['example_test'])
            elif args.testcasemodel.benchmark=='mbppx':
                Ptests,pyfns=PtestProcess_mbpp(item)
           
            if len(Ptests)<1:
                print('len(Ptests)<1')
                continue
                
            for index,pythoncode in enumerate(item['pythoncode']):
                test_code=pythoncode+'\n'+testcode(pyfns,Ptests)
                snippet_f=path_utils(f'tmp/python/{item['name']}/{index}.py')
                snippet_f.parent.mkdir(parents=True, exist_ok=True) 
                snippet_f.write_text(test_code)
                args1=(test_code,item['task_id'], 'python','tmp/python')
                future = executor.submit(py_correctness_output, *args1)
                futures.append(future)
        results = defaultdict(list)
        for index,future in enumerate(tqdm(futures,total=len(futures))):        
            result = future.result()
            pyoutput0=result['result']
            if pyoutput0=="":
                continue
            pyoutput=pyoutput0.split('\n')[0:-1]
            if pyoutput:
                pyoutput1=[]
                for out in pyoutput:
                    if '<+>' in out or '<str>' in out:
                        pyoutput1.append(out)
                if pyoutput1:
                    results[result['id']].append(pyoutput1)
                
    for index,item in enumerate(batchtest):
        if args.testcasemodel.benchmark=='multiple':
            Ptests,pyfns=PtestProcess(item['example_test'])
        elif args.testcasemodel.benchmark=='mbppx':
            Ptests,pyfns=PtestProcess_mbpp(item)
        if len(Ptests)<1:
            continue
        
        try:
            value=results[int(item['task_id'])]
            greedyoutput=value[0]
        except:
            continue
        try:
            lastpyoutput=findmax(value)
        except:
            for i in value:
                print('len',len(i))
            assert 0
    
        ins1,outs1=gentest(lastpyoutput,Ptests)
        ins2,outs2=gentest(greedyoutput,Ptests)
        print(ins1,outs1)
        if len(ins1)>=1:
            mydir={'task_id':item['task_id'],'inputs':ins1,'fnname':pyfns,'outputs':outs1,'Greedinputs':ins2,'Greedoutputs':outs2,'usage':item['usage']}
            write_jsonl(args.testcasemodel['resultpath'],mydir,'a')
            
def bestofns(argspath,idrange=None):
    args =  Config.fromfile(argspath)   
    for tmp in range(0,2):
        logger.info(f'tmp:{tmp}')
        args.testcasemodel['temperature']=[args.testcasemodel['temperature'][0]+0.1*tmp]
        try:
            benchmark=read_jsonl(args.testcasemodel['resultpath'],'task_id')
            haveread=[]
            for item in benchmark:
                haveread.append(item['task_id'])
        except:
            haveread=[]
        benchmark2=read_jsonl_batch(args.pythonmodel['resultpath'],1,idrange,haveread)
        testbatch=read_jsonl_batch(args.testcasemodel['datapath'],1,idrange,haveread)
        logger.info(f'len(haveread):{len(haveread)}')
        testcasemodel=build_model(args.testcasemodel)
        for batchpy,testbatch in zip(benchmark2,testbatch):
            logger.info('begin')
            batchtest=testcasemodel.generate(testbatch,'gentests')
            testcaseval(args,batchpy,batchtest)
        logger.info('over')
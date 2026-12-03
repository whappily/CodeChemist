import os
import sys
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
from mmengine.config import Config
from models import build_model
from evaluation import build_evaluation
import os
from utils.core_utils import import_funs_from_path,logger,write_jsonl,write_jsonls
# from utils.code_utils import extract_code
from utils.io_utils import LANGUAGE_NAME,getdatasset,readparquetbatch_liv,decomopress,calculatepass,read_jsonl,read_jsonl_batch_live
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
from tqdm.auto import tqdm
from collections import Counter
import numpy as np
from utils.io_utils import getmyargs




def findmax(arr):
    data = np.array(arr)  # 避免不规则时报错
    results = []
    for col in data.T:  # 遍历每一列
        filtered = [x for x in col if x not in ('', 'error0', 'error1')]
        if filtered==[]:  # 避免整列都是空
            results.append('')
            continue
        most_common_char = Counter(filtered).most_common(1)[0][0]
        results.append(most_common_char)
    return results




def gentestcodefn0(language):
    testcodefn = import_funs_from_path(f'evaluation/Agnostics/{language}_o.py','testcodefn')
    return testcodefn
def gentestcodefn(language):
    testcodefn = import_funs_from_path(f'evaluation/Agnostics/{language}.py','testcodefn')
    return testcodefn
def selectcodefn(language):
    testcodefn = import_funs_from_path(f'evaluation/Agnostics/select{language}.py','testcodefn')
    return testcodefn


def pythonvote(argspath):
    args =  Config.fromfile(argspath)
    testcodefn=import_funs_from_path(f'evaluation/Agnostics/python_o.py','testcodefn')
    havegenss=[]
    outputs1={}
    inputs1={}
    if os.path.isfile(args.testcasemodel['resultpath']):
        for havegen in getdatasset(args.testcasemodel['resultpath'],"task_id"):
            inputs1={havegen["task_id"]:havegen['input']}
            outputs1={havegen["task_id"]:havegen['output']}
            if len(havegen['output'])>=15:
                havegenss.append(havegen["task_id"])
    for tmp in range(0,5):
        if len(havegenss)==499:
            return 0
        print('tmps:',tmp)
        print(havegenss)
        print(len(havegenss))
        args.testcasemodel['temperature']=[args.testcasemodel['temperature'][0]+0.1*tmp]
        testcasemodel=build_model(args.testcasemodel)
        codegen_list=readparquetbatch_liv(args.pythonmodel['datapath'],10,None,havegenss)

        def tasks(executor,gentestbatch):
            futures=[]
            for testitem in gentestbatch:
                testinput=testitem['gentests']
                if not testinput:
                    continue
                test_cases=decomopress(testinput)
                if len(test_cases)<1:
                    continue
                questionid=testitem["task_id"]
            # Python Vote
                for codeid in range(0,10):
                    snippet_f=f'{args.pythonmodel['output_dir']}/{questionid}/{codeid}.py'
                    if os.path.isfile(snippet_f):
                        future=executor.submit(testcodefn,questionid,codeid,snippet_f,test_cases)
                        futures.append(future)
                    else:
                        print(snippet_f)
            return futures
                
        with ThreadPoolExecutor(max_workers=15) as executor:
            for index,batch in enumerate(codegen_list):
                print("begin",index)
                testcasebatch=testcasemodel.generate(batch,'gentests')
                futures=tasks(executor,testcasebatch)
                lastresults = defaultdict(list)
                for future in tqdm(as_completed(futures),total=len(futures)):
                    results=future.result()
                    lastresults[results["taskid"]].append(results["output0"])
                        
                for testitem in testcasebatch:
                    id=testitem["task_id"]
                    output0=findmax(lastresults[id])
                    if output0==[]:
                        continue
                    test_cases=decomopress(testitem['gentests'])
                    if len(output0)!=len(test_cases):
                        print(len(output0),len(test_cases))
                        assert 0
                    intrs=[]
                    outrs=[]
                    if id in inputs1.keys():
                        intrs=inputs1[id]
                        outrs=outputs1[id]
                    
                    for intr,outr in zip(test_cases,output0):
                        if outr not in [''] and intr not in intrs:
                            intrs.append(intr)
                            outrs.append(outr)
      
                    if len(outputs1[id])>=15:
                        outputs1[id]=outputs1[id][0:15]
                        inputs1[id]=inputs1[id][0:15]
                        havegenss.append(id)
                    write_jsonl(args.testcasemodel['resultpath'],{"task_id":id,'input':inputs1[id],'output':outputs1[id]})
                print(f'batch:{index} over')
     

def stage1(name,language):
    
    dic2={
            "argspath":f"configs/ag_livecodebench_x.py",
            "name":name,
        }
    argspath=getmyargs(dic2)
    args =  Config.fromfile(argspath)
    logger.add_file_handler(args.output_dir+'/stage1.log')
    logger.info(f'modelname:{args.pythonmodel['modelname']}')
    logger.info('stage1')
    # 'python','cpp','java
    arg0=getattr(args,f'{language}model')
    codemodel=build_model(arg0)
    codegen_list=readparquetbatch_liv(args.pythonmodel['datapath'],10,None,None)
    for index,batch in enumerate(codegen_list):
        logger.info(f'stage1:{index}')
        logger.info(language)
        codemodel.generate(batch,LANGUAGE_NAME[language])
    if language=='python':
         pythonvote(argspath)
    print('Over')



def stage1s(name1,language1):
    benchmark='livecodex'
    names=name1.split('+')
    languages=language1.split('+')
    for language in languages:
        for name in names:
            print(language,name)
            dic2={
                    "argspath":f"configs/{benchmark}.py",
                    "name":name,
                }
            print(dic2)
            stage1(name,language)


def evaluationx(name,language):
    dic2={
        "argspath":"configs/ag_livecodebench_x.py",
        "name":name,
         }
    print(dic2)
    argspath=getmyargs(dic2)
    args =  Config.fromfile(argspath)
    logger.add_file_handler(args.output_dir+f'/{language}_evaluations.log')
    logger.info('evaluations')
    codemodel=getattr(args, f"{language}model")
    evaluation=build_evaluation(codemodel.evaluation)
    codegen_list=readparquetbatch_liv(args.pythonmodel['datapath'],10,None,None)
    for index,batch in enumerate(codegen_list):
        print('begin',index)
        evaluation.test(batch,f'{language}pass')
        print('over',index)
        del batch
    print('evaluations Over')






 
        
def selectOurx(name,language):
    
    dic2={
            "argspath":"configs/ag_livecodebench_x.py",
            "name":name,
         }
    print(dic2)
    argspath=getmyargs(dic2)
    
    args =  Config.fromfile(argspath)
    codemodel=getattr(args, f"{language}model")
    testmodel=args.testcasemodel

    language=codemodel['language']
    havapass=[]
    try:
        resultpass=read_jsonl(codemodel['selectpath'],'task_id')
        for item in resultpass:
            havapass.append(item['task_id'])
    except:
        pass
    print(havapass)
    gentests=read_jsonl_batch_live(testmodel['resultpath'],10,None,havapass,'task_id')
    testcodefn =import_funs_from_path(f'evaluation/Agnostics/{language}.py','testcodefn')
    futures=[]
    with ThreadPoolExecutor(max_workers=33) as executor:
        for index,itembatch in enumerate(gentests):
            for item in itembatch:
                questionid=item["task_id"]
                for codeid in range(0,15):
                    snippet_f=f'{codemodel['code_output_dir']}/{questionid}/{codeid}{LANGUAGE_NAME[language]}'
                    if not os.path.isfile(snippet_f):
                        print(snippet_f)
                        continue 
                    args1=(questionid,codeid,snippet_f,item)
                    future = executor.submit(testcodefn, *args1)
                    futures.append(future)
            results = defaultdict(list)
            
            for index,future in enumerate(tqdm(futures,total=len(futures))):
                result = future.result()
                results[result["task_id"]].append(result["result"])
                if len(results[result["task_id"]])==15:
                    # assert not (index+1) % 10
                    max_value = max(results[result["task_id"]])  # 找到最大值
                    maxindex= results[result["task_id"]].index(max_value)  # 返回最大值的索引
                    write_jsonl(codemodel['selectpath'],{"task_id":result["task_id"],f'{language}ours':maxindex,f'{language}_results':results[result["task_id"]]}) 
                    del results[result["task_id"]]
            futures=[]
            print('batch',index)
 


    

# def methods(benchmark,name1,language1,methods='vote'):
def methods(name1,language1,methods='llmjudge'):
    # llmjudge+vote

    bestofns=import_funs_from_path(f'baselines/livecode/{methods}.py','bestofns')
    names=name1.split('+')
    languages=language1.split('+')
    methods=methods.split('+')
    for name in names:
        for language in languages:
            bestofns(name,language,'Sstar')
    
    


if __name__ == "__main__":
    if len(sys.argv) > 2:
        print(sys.argv)
        arr = sys.argv[1:]
        function_name = arr[0]  # 获取传递的函数名
        args=arr[2:]
        print(args)
        globals()[function_name](*args)
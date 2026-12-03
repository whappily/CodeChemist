from utils.project_paths import output_path
import os
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
from mmengine.config import Config
from utils.core_utils import logger
from utils.io_utils import getdatasset,calculatepass
from scripts.run_experiment import getmyargs
from utils.io_utils import read_jsonl,write_jsonls
import numpy as np
import shutil


def getpass(results,name,target=1.0):
    n=15
    corrects=[]
    totals=[]
    pass1corrects=[]
    for item in results:
        pythonpass=item[name]
        if len(pythonpass)!=n:
            print(item)
            assert 0
        assert len(pythonpass)==n
        correct=0
        for it in pythonpass:
            if(it)==target:
                correct+=1
        corrects.append(correct)
        totals.append(n)
        if(pythonpass[0])==target:
            pass1corrects.append([1])
        else:
            pass1corrects.append([0])
    pass1510=calculatepass(totals,corrects)
    pass1=calculatepass([1] * len(pass1corrects),pass1corrects)
    return pass1,pass1510,len(pass1corrects)
    
    
    
# def getpass(results,name,target=1.0):
#     pass1510=calculatepass(results,name,target)
#     return 1,pass1510,1




def getselectpass(resultselect,resultcpp,language,target=1.0):
   
    getindex={}
    sumss=0
    for select in resultselect:
        if 'task_id' in select.keys():
            getindex[select['task_id']]=int(select[f'{language}ours'])
            # getindex[select['task_id']]=int(select[f'cppours'])
            
            sumss+=1
        elif 'id' in select.keys():
            getindex[select['id']]=int(select[f'{language}ours'])
            sumss+=1
    pass1corrects=[]
    print(language)
    for ids,item in enumerate(resultcpp):
        if 'result' in item.keys():
            codepass=item['result']
        elif f'{language}pass' in item.keys():
            codepass=item[f'{language}pass']
        try:
            index=getindex[item['task_id']]
        except:
            index=0
            sumss+=1
        if(codepass[index])==target:
            pass1corrects.append([1])
        else:
            pass1corrects.append([0])
    pass1=calculatepass([1] * len(pass1corrects),pass1corrects)
    return pass1,len(pass1corrects)


def getselectpass_livecode(resultselect,resultcpp,language,target=1.0):
    getindex={}
    sumss=0
    for select in resultselect:
        if 'id' in select.keys():
            select['task_id']=select['id']
        getindex[select['task_id']]=int(select[f'{language}ours'])
        sumss+=1
    pass1corrects=[]
    
    for ids,item in enumerate(resultcpp):
        codepass=item['result']
        try:
            index=getindex[item['task_id']]
        except:
            index=0
            sumss+=1
        if(codepass[index])==target:
            pass1corrects.append([1])
        else:
            pass1corrects.append([0])
    pass1=calculatepass([1] * len(pass1corrects),pass1corrects)
    return pass1,len(pass1corrects)


def computerpass(argspath,language):
    args =  Config.fromfile(argspath)
    qid='task_id'
    if 'livecodex' in argspath:
        target=1.0
        name='result'
    else:
        target=True
        name='result'
    args1=getattr(args, f"{language}model")
    if os.path.exists(args1.evaluation['resultpath']):
        results=getdatasset(args1.evaluation['resultpath'],'task_id')
        pass1,pass1510,lengs=getpass(results,name,target)
        logger.info(f'{lengs}_{language}_{name}:{pass1}{pass1510}')
        return pass1510
        
    


def computerselectpass(argspath,language,method,pass1_van):
        args =  Config.fromfile(argspath)
        args1=getattr(args, f"{language}model")
        if 'livecodex' in argspath and method in ['Ours']:
            target=1.0
            qid='task_id'
            dirs0=args['output_dir']+f'/{method}'
  
        else:
            target=True
            qid='task_id'
            dirs0=args1['output_dir']+f'/{method}'
        path=dirs0+f'/{language}_{method}.jsonl'
    
        if not os.path.exists(path):
            print(path)
            assert 0
        if os.path.exists(args1.evaluation['resultpath']) and os.path.exists(path):

            results=getdatasset(args1.evaluation['resultpath'],qid)
            resultselect=getdatasset(path,qid)
            if 'livecodex' in argspath:
                pass1,number=getselectpass_livecode(resultselect,results,language,target)
            else:
                pass1,number=getselectpass(resultselect,results,language,target)
            logger.info(f'{number}___{language}_{method}:{pass1[0]} ({round(((pass1[0]-pass1_van[0])*100/pass1_van[0]).item(), 2)}%)')
            return pass1
            



def computers(name1,methods1,languages1,benchmark='multiple'):
    names=name1.split('+')
    methods=methods1.split('+')
    languages=languages1.split('+')
    for name in names:
        dic2={
                "argspath":f"configs/{benchmark}.py",
                "name":name,
            }
        argspath=getmyargs(dic2)
        dirs=argspath.replace('args.json','result.log')
        logger.switch_log_file(dirs,'a')
        for language in languages:
            logger.info('computer pass')
            pass1=computerpass(argspath,language)
            logger.info('Ours')
            if language!='python':
                for method in methods:
                    computerselectpass(argspath,language,method,pass1)




def computertokens_llmjudge(method='Sstar'):
    base=output_path()
    modelname='deepseekV3.1'
    datasets='multiple'
    llmjudge={}
    for language in ['lua']:
        index=0
        datas=read_jsonl(base+f'/{datasets}/{modelname}/Othermethod/{language}_{method}.jsonl')
        sums=0
        for data in datas:
            index+=1
            sums+=data['usedtokens']
        llmjudge[language]=sums/index
    print(llmjudge)
    return llmjudge

def computertokens():
    base=output_path()
    modelname='Qwen2_5_32B'
    datasets='multiple'
    
    mdic={}
    baseline={}
    
    for language in ['python']:
        datas=read_jsonl(base+f'/{datasets}/{modelname}/code/{language}.jsonl')
        Vanilla=0
        tenss=0
        index=0
        for data in datas:
            index+=1
            Vanilla+=data['usage'][0][0]
            for usage in data['usage']:
                tenss+=usage[1]
            tenss=tenss+usage[0]-usage[1]
        baseline[language]=Vanilla/index
        mdic[language]=tenss/index
    for language in ['java','cpp','lua']:
        datas=read_jsonl(base+f'/{datasets}/{modelname}/code/{language}.jsonl')
        Vanilla=0
        tenss=0
        index=0
        for data in datas:
            index+=1
            Vanilla+=data['usage'][0][0]
            for usage in data['usage']:
                tenss+=usage[1]
            tenss+=(usage[0]-usage[1])*4
        baseline[language]=Vanilla/index
        mdic[language]=tenss/index
        
    for language in ['test']:
        datas=read_jsonl(base+f'/{datasets}/{modelname}/H2Ltestcases.jsonl')
        Vanilla=0
        index=0
        for data in datas:
            index+=1
            Vanilla+=data['usage'][0][0]
        print(Vanilla/index)
        mdic[language]=Vanilla/index
    
    vote={}
    ours={}
    ours1={}
    llmjudge={}
    judges=computertokens_llmjudge()
    for language in ['java','cpp','lua']:
        vote[language]=mdic[language]+mdic['test']
        ours[language]=mdic[language]+mdic['test']+mdic['python']
        ours1[language]=vote[language]+baseline['python']
        llmjudge[language]=mdic[language]+judges[language]
    # print('mdic',mdic)
    del baseline['python']
    vote['val']=np.mean(list(vote.values()))
    ours['val']=np.mean(list(ours.values()))
    ours1['val']=np.mean(list(ours1.values()))
    baseline['val']=np.mean(list(baseline.values()))
    llmjudge['val']=np.mean(list(llmjudge.values()))
    
    print('vote',vote)
    print('ours',ours)
    print('ours1',ours1)
    print('baseline',baseline)
    print('llmjudge',llmjudge)
    



def computertokens1():
    base=output_path()
    modelname='Qwen2_5_32B'
    datasets='multiple'
    
    baseline={}
    
    for language in ['python']:
        datas=read_jsonl(base+f'/{datasets}/{modelname}/code/{language}.jsonl')
        Vanilla=0
        index=0
        for data in datas:
            index+=1
            Vanilla+=data['usage'][0][0]
        baseline[language]=Vanilla/index
    for language in ['java','cpp','lua']:
        datas=read_jsonl(base+f'/{datasets}/{modelname}/code/{language}.jsonl')
        Vanilla=0
        index=0
        for data in datas:
            index+=1
            Vanilla+=data['usage'][0][0]
        baseline[language]=Vanilla/index
    
    baseline['val']=np.mean(list(baseline.values()))
    print('baseline',baseline)
    
    
def computertokens2():
    
    modelname='Qwen2_5_32B'
    datasets='multiple'
    base=output_path(datasets, modelname, "selfdebug")
    baseline={}
    dic1={'cpp':459.15,'lua':327.93,'java':620.70}
    for language in ['java','cpp','lua']:
        datas=read_jsonl(base+f'/{language}_selfdebug.jsonl')
        Vanilla=0
        index=0
        for data in datas:
            
            try:
                
                for usages in data['usage']:
                    Vanilla+=usages[0]+data['usage'][0][1]
                index+=1
            except:
                pass
        print(Vanilla,index)
        baseline[language]=Vanilla/index+dic1[language]
    
    baseline['val']=np.mean(list(baseline.values()))
    print('baseline',baseline)



# 4o_mini+

# lua+
if __name__ == "__main__":
    computers('Qwen2_5_32B','Ours','lua','livecodex')
    # computertokens_llmjudge()

    # aa='deepseek+4o_mini+Qwen2_5_1d5B+Qwen2_5_7B+Qwen2_5_3B+Qwen2_5_14B+Qwen2_5_3_32B+Qwen2_5_32B'

    # ben=['multiple','mbppx','liv']
    # computers('Qwen2_5_1d5B','multiple')
    # computertokens()
    # computertokens('xxxx')
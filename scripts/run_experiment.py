import os
import sys
import time
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
from mmengine.config import Config
from models import build_model
from utils.core_utils import import_funs_from_path, logger
from utils.io_utils import getdatassetbatch,read_jsonl,getmyargs
from evaluation import build_evaluation


def codegen(args):

    language=args['language']
    outname=f'{language}code'
    logger.info(f'modelname:{args['modelname']}')
    logger.info(f'language:{language}')
    model=build_model(args)
    havas=[]
    try:
        items=read_jsonl(args['resultpath'],'task_id')
        for item in items:
            havas.append(int(item['task_id']))
    except:
        havas=[]
    logger.info(havas)
    codegen_list=getdatassetbatch(args['datapath'],2,'',None,havas)
    for index, batch in enumerate(codegen_list):
        model.generate(batch, outname)
        logger.info(f"index:{index}")
    logger.info(f"{language} generation finished")


def hplvote(benchmark,names,language1):
    names=names.split('+')
    for name in names:
        dic2={
                "argspath":f"configs/{benchmark}.py",
                "name":name,
            }
        print(dic2)
        argspath=getmyargs(dic2)
        args =  Config.fromfile(argspath)
        selectpath=f'selection/cross_language_cpp.py'
        logger.info(selectpath)
        pythonvote=import_funs_from_path(selectpath,'bestofns')

        pythonvote(args.cppmodel,args.testcasemodel)
        logger.info('hplvote over')

def stage1s(benchmark,name1,language1):
    names=name1.split('+')
    languages=language1.split('+')
    for language in languages:
        for name in names:
            t0 = time.time()
            dic2={
            "argspath":f"configs/{benchmark}.py",
            "name":name,}
            print(dic2)
            argspath=getmyargs(dic2)
            if language=='test':
                pythonvote = import_funs_from_path("selection/python_selector.py", "bestofns")
                pythonvote(argspath)
                continue
            args =  Config.fromfile(argspath)
            logger.add_file_handler(args.output_dir+'/stage1.log','a')
            args0=getattr(args,f'{language}model')
            logger.info('stage1 begin')
            logger.info(argspath)
            codegen(args0)
            logger.info('stage1 over')
            logger.info(f'{language} time:{time.time()-t0}')


def evaluations(benchmark,names,languages):
    # 
    names=names.split('+')
    languages=languages.split('+')
    for language in languages:
        for name in names:
            print(language,name)
            dic2={
                    "argspath":f"configs/{benchmark}.py",
                    "name":name,
                }
            print(dic2)
            argspath=getmyargs(dic2)
            args =  Config.fromfile(argspath)
            logger.add_file_handler(args.output_dir+'/resultlast.log')
            logger.info('evaluation')
            arg0=getattr(args,f'{language}model')
            evalu=arg0.evaluation    
            javaeval=build_evaluation(evalu)
            javaeval.test()
            logger.info('evaluations over')




def allstages(benchmark,names,languages,stages):
    stages=stages.split('+')
    for stage in stages:
        {"stage1s": stage1s, "evaluations": evaluations}[stage](benchmark, names, languages)


if __name__ == "__main__":
    if len(sys.argv) > 2:
        arr = sys.argv[1:]
        function_name = arr[0]  # 获取传递的函数名
        args=arr[1:]
        globals()[function_name](*args)
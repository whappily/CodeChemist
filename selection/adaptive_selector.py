from typing import *
from utils.core_utils import logger,import_funs_from_path
import gc
from utils.io_utils import read_jsonl_batch,read_jsonl,write_jsonl,read_jsonl_humanevalx
from tqdm.auto import tqdm
import os

from mmengine.config import Config




def bestofns(argspath,language,method='Ours'):
    
    args =  Config.fromfile(argspath)
    argsmodel=getattr(args,f'{language}model')
    testcasemodel=args.testcasemodel
    logger.info({"temperature":argsmodel['temperature']})
    logger.info({"n_samples":argsmodel['n_samples']}) 
    logger.info({"language":language}) 
    logger.info({"method":method}) 
    dirs0=argsmodel['output_dir']+f'/{method}'
    os.makedirs(dirs0, exist_ok=True)
    argsmodel['selectpath']=dirs0+f'/{language}_{method}.jsonl'
    tmp0=f'{argsmodel['output_dir']}/evaluation/{language}{method}'
    havapass=[]
    try:
        resultpass=read_jsonl(argsmodel['selectpath'],'task_id')
        for item in resultpass:
            havapass.append(item['task_id'])
    except:
        pass
    print(len(havapass))
    method_dirs = {'Sstar': 's_star', 'llmjudge': 'llm_judge', 'selfdebug': 'self_debug', 'selfVerification': 'self_verification', 'vote': 'majority_vote'}
    method_root = 'selection' if method == 'Ours' else 'baselines'
    method_name = method if method == 'Ours' else method_dirs[method]
    xbestofn=import_funs_from_path(f'{method_root}/{method_name}/selector.py','xbestofn')
    xbestofn(havapass,argsmodel,testcasemodel,language,tmp0)
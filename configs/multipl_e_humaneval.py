from utils.project_paths import output_path, project_path

from datetime import datetime
from utils.path_utils import getmodelspath,getdatasetpath,getsftmodelpath
from utils.core_utils import Logger,logging
import os
import json

def getprompt(benchmark):
    if benchmark=='humanevalx':
        return 



class GetArg:
    def __init__(self,config):
        self.modelname=config['name']
        self.benchmark='multiple'
        self.output_dir0=output_path(self.benchmark, self.modelname)
        self.output_dir=config.get('self.output_dir',self.output_dir0)
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
    def gencode(self,language):
        
        if language=='python':
            datapath=project_path('datasets', 'multiple', 'humaneval-python.jsonl')
        else:
            datapath=project_path('datasets', 'MultiPL-E', f'humaneval-{language}', 'test-00000-of-00001.parquet')
        return dict(
        type="openai", 
        seed=42,
        temperature = [0.0], 
        mutitemp=False,
        top_p= 0.95,
        max_tokens= 4096,
        output_dir=self.output_dir,
        resultpath = f"{self.output_dir}/code/{language}.jsonl",
        n_samples = [1],
        benchmark=self.benchmark,
        tensor_parallel_size = 1, 
        frequency_penalty=0,
        id_range = None ,   
        language=language,
        stop='###',
        prompt=project_path('models/prompts/humaneval_code.py'),
        pyprompts=project_path('datasets/multiple/humaneval-pyprompt.jsonl'),
        max_model_len=4096,
        codename=f'{language}code',
        datapath=datapath,
        modelname=self.modelname,
        batch_size=32,
        selectpath=f"{self.output_dir}/select_{language}.jsonl",
        evaluation=dict(
            type="humanevalx",
            datapath=datapath,
            inputpath=f"{self.output_dir}/code/{language}.jsonl",
            resultpath=f"{self.output_dir}/code/result_{language}.jsonl",
            log_path=f"{self.output_dir}/log/results.log",
            language=language,
            output_dir=self.output_dir,
            num_process_evaluate=16,
            timeout=6,
            offline_evaluation=False,
            batch_size=10,
            Greedy=False,
            codename=f'{language}code',
            benchmark=self.benchmark
    )
       )
    def gentestcase(self):
        return dict(
        type="openai",  
        seed=43,              
        temperature = [0.4],
        mutitemp=False,
        top_p= 0.95,
        max_tokens= 4096,   
        frequency_penalty=0.4,  
        # output_dir = f"{self.output_dir}/H2Ltestcases.jsonl",   
        datapath=getdatasetpath('multiple')+f'/humaneval-python.jsonl',
        resultpath=  f"{self.output_dir}/H2Ltestcases.jsonl",   
        resultpathcpp=  f"{self.output_dir}/H2Ltestcasescpp.jsonl",
        resultpathio=  project_path('datasets/multiple/multiple-deepseek-io.jsonl'),
        n_samples = [1],
        tensor_parallel_size = 1, 
        greedy = True,     
        id_range = None ,      
        prompt=project_path('oracle/prompts/humaneval_oracle_prompt.py'),
        language='test',
        use_vllm=True,
        dtype='bfloat16',
        stop='###',
        max_model_len=4520,
        batch_size=164,
        modelname=self.modelname,
        codename='gentest',
        benchmark=self.benchmark
    )
        
        
def getarg(config):
    GetArg0=GetArg(config)
    outsdict={
        'output_dir':GetArg0.output_dir,
        'pythonmodel':GetArg0.gencode('python'),
        'testcasemodel':GetArg0.gentestcase(),
        'cppmodel':GetArg0.gencode('cpp'),
        'javamodel':GetArg0.gencode('java'),
        'rustmodel':GetArg0.gencode('rust'),
        'luamodel':GetArg0.gencode('lua'),}
        # 'evaluation': GetArg0.genval()}      
    with open(f'{GetArg0.output_dir}/args.json', 'w') as f:
        json.dump(outsdict, f, indent=2)
    return f'{GetArg0.output_dir}/args.json'





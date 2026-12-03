from utils.project_paths import output_path, project_path

from datetime import datetime
from utils.path_utils import getmodelspath,getdatasetpath,getsftmodelpath
from utils.core_utils import Logger,logging
import os
import json


class GetArg:
    def __init__(self,config):
        
        self.modelname=config['name']
        self.benchmark='livecodex'
        self.output_dir0=output_path(self.benchmark, self.modelname)
        self.output_dir=config.get('self.output_dir',self.output_dir0)
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
        
    def gencode(self,language):
        return dict(
        type="livecodex", 
        seed=42,
        temperature = [0.0,0.4,0.6,0.7,0.9,1.1],
        n_samples = [1,3,3,3,3,3], 
        # temperature = [0.0,0.7,0.9,1.1],
        # n_samples = [1,3,3,3,3], 
        mutitemp=False,
        top_p= 0.95,
        max_tokens= 4096,
        output_dir = self.output_dir,
        code_output_dir=output_path("livecodex_code", self.modelname, language),
                
        tensor_parallel_size = 1, 
        frequency_penalty=0,
        id_range = None ,   
        language=language,
        stop='###',
        prompt=project_path('models/prompts/livecodebench_code.py'),
        max_model_len=4096,
        codename='gencode',
        datapath=getdatasetpath('livecodex'),
        modelname=self.modelname,
        batch_size=32,
        selectpath=f"{self.output_dir}/select_{language}.jsonl",
        # resultpath = f"{self.output_dir}/{language}.jsonl",
        evaluation=dict(
            type="livecodex",
            inputpath = output_path("livecodex_code", self.modelname, language),
            resultpath=f"{self.output_dir}/code/result_{language}.jsonl",
            log_path=f"{self.output_dir}/results.log",
            language=language,
            output_dir=self.output_dir,
            num_process_evaluate=16,
            timeout=6,
            offline_evaluation=False,
            batch_size=82,
            Greedy=False
    )
       )
    def gentestcase(self):
        return dict(
        type="livecodex",  
        seed=43,              
        temperature = [0.5],
        mutitemp=False,
        top_p= 0.95,
        max_tokens= 4096,   
        frequency_penalty=0.4,  
        resultpath=  f"{self.output_dir}/H2Ltestcases.jsonl", 
        n_samples = [1],
        tensor_parallel_size = 1, 
        greedy = True,     
        id_range = None ,      
        # prompt=project_path('models/prompts/livecodebench_test.py'),
        prompt=project_path('oracle/prompts/livecodebench_input_prompt.py'),
        datapath=getdatasetpath('livecodex'),
        language='test',
        use_vllm=True,
        dtype='bfloat16',
        stop='###',
        max_model_len=4520,
        batch_size=164,
        modelname=self.modelname,
        codename='gentest',
    )
   
        
        
def getarg(config):
    GetArg0=GetArg(config)
    outsdict={
        'output_dir':GetArg0.output_dir,
        'pythonmodel':GetArg0.gencode('python'),
        'testcasemodel':GetArg0.gentestcase(),
        'cppmodel':GetArg0.gencode('cpp'),
        'rmodel':GetArg0.gencode('r'),
        'Juliamodel':GetArg0.gencode('Julia'),
        'OCamlmodel':GetArg0.gencode('OCaml'),
        'javamodel':GetArg0.gencode('java'),
        'luamodel':GetArg0.gencode('lua'),}   
    with open(f'{GetArg0.output_dir}/args.json', 'w') as f:
        json.dump(outsdict, f, indent=2)
    return f'{GetArg0.output_dir}/args.json'





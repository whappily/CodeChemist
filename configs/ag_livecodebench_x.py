from configs.base import BenchmarkConfig
from utils.path_utils import getdatasetpath
from utils.project_paths import output_path, project_path


class GetArg(BenchmarkConfig):
    benchmark = 'livecodex'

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
    return GetArg(config).write_args(('cpp', 'r', 'Julia', 'OCaml', 'java', 'lua'))

from configs.base import BenchmarkConfig
from utils.path_utils import getdatasetpath
from utils.project_paths import project_path


class GetArg(BenchmarkConfig):
    benchmark = 'multiple'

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
    return GetArg(config).write_args(('cpp', 'java', 'rust', 'lua'))

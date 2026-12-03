from utils.core_utils import MOUDLE
from utils.io_utils import build_prompt
import itertools
from collections import defaultdict
import asyncio
from pathlib import path_utils
from .model_base import async_qwen,generate_responses
import os
from utils.code_utils import livecodefilter


      
@MOUDLE.register_module(name='livecodex')
class VLLMModel:
    def __init__(self, **args):
        self.args=args
        self.sampling_params=[]
        self.get_prompt=build_prompt(self.args['prompt'])
        for tem,n in zip(self.args['temperature'],self.args['n_samples']):
            self.sampling_params.append(dict(
            n= n,
            temperature=tem,
            top_p= self.args.get('top_p', 0.95),
            max_tokens=self.args['max_tokens'],
            frequency_penalty=self.args.get('frequency_penalty', 0),
            presence_penalty=0,) )

    def generate(self,batch,outname):
        lens=len(self.sampling_params)
        def gettasks():
            tasks = []
            for obj in batch:
                if '.' in outname:
                    base0=f'{self.args['output_dir']}/{obj['question_id']}'
                    base1=base0+f'/0{outname}'
                    if os.path.exists(base1) and os.path.getsize(base1) != 0:
                        print('continue',obj['question_id'])
                        continue
                prompt= self.get_prompt(obj,self.args['language'])
                for params in  self.sampling_params:
                    tasks.append(async_qwen(self.args['modelname'],prompt,params,obj,self.args['language'],livecodefilter))
            return tasks
        tasks=gettasks()
        results =asyncio.run(generate_responses(tasks))
        lastresult=defaultdict(list)
        testcases=[]
        for result in results:
            lastresult[result['task_id']].append(result['results'])
            if len(lastresult[result['task_id']])==lens:
                value=list(itertools.chain(*lastresult[result['task_id']]))
                # code生成
                if '.' in outname:
                    for codeid,output in enumerate(value): 
                        if output:
                            base0=path_utils(f'{self.args['code_output_dir']}/{result['task_id']}')
                            base0.mkdir(parents=True, exist_ok=True)
                            snippet_f = base0/f'{codeid}{outname}'
                            snippet_f.write_text(output)
                else:
                     testcases.append({'task_id':result['task_id'],'pytests':value[0]})
        return testcases
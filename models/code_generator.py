from utils.core_utils import read_json_batch,write_jsonl,MOUDLE,logger
import itertools
from collections import defaultdict
from utils.io_utils import build_prompt
import asyncio
from .model_base import async_qwen,generate_responses
from utils.code_utils import filterfnc



@MOUDLE.register_module(name='openai')
class VLLMModel:
    def __init__(self, **args):
        self.args=args
        self.sampling_params=[]
        for tem,n in zip(self.args['temperature'],self.args['n_samples']):
            self.sampling_params.append(dict(
            n= n,
            temperature=tem,
            top_p= self.args.get('top_p', 0.95),
            max_tokens=self.args['max_tokens'],
            frequency_penalty=self.args.get('frequency_penalty', 0),
            presence_penalty=0,) )

   
    def generate(self,batchitem,outname):
        get_prompt=build_prompt(self.args['prompt'])
        tasks = []
        for obj in batchitem:
            prompt=get_prompt(obj,self.args['language'])
            for params in  self.sampling_params:
                tasks.append(async_qwen(self.args['modelname'],prompt,params,obj,self.args['language'],filterfnc))
        results =asyncio.run(generate_responses(tasks))
        mydics=[]
        lastresult=defaultdict(list)
        usage=defaultdict(list)
        for result in results:
            lastresult[result['task_id']].append((result['results']))
            usage[result['task_id']].append((result['usage']))
        for obj in batchitem:
            if obj['task_id'] not in lastresult.keys():
                continue
            value=list(itertools.chain(*lastresult[obj['task_id']]))
   
            if 'code' in outname:
                # assert len(value)==10
                obj[outname]=value
                obj['usage']=usage[result['task_id']]
                write_jsonl(self.args['resultpath'],obj)
            else:
                if self.args['benchmark']=='multiple':
                    mydic={'task_id':obj['task_id'],'name':obj['name'],'pytests':value[0],'example_test':obj['example_test'],'usage':usage[result['task_id']]}
                elif self.args['benchmark']=='mbppx':
                    mydic={'task_id':obj['task_id'],'name':obj['name'],'pytests':value[0],'usage':usage[result['task_id']]}
                mydics.append(mydic)
            del lastresult[obj['task_id']]
        assert not lastresult
        return mydics
            
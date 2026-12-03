from configs.multipl_e_humaneval import GetArg as GetArgMultiple
from utils.project_paths import project_path



class GetArg(GetArgMultiple):
    benchmark = 'mbppx'

    def gencode(self,language):
        config_dict = super().gencode(language)
        if language=='python':
            datapath=project_path('datasets', 'multiple', 'mbpp-python.jsonl')
        else:
            datapath=project_path('datasets', 'multiple', f'mbpp-{language}', 'test-00000-of-00001.parquet')
        config_dict['datapath']=datapath
        config_dict['prompt']=project_path('models/prompts/mbpp_code.py')
        config_dict['pyprompts']=project_path('datasets/multiple/mbpp-pyprompt.jsonl')

        return config_dict
    def gentestcase(self):
        config_dict = super().gentestcase()
        config_dict['datapath']=project_path('datasets/multiple/mbpp-python.jsonl')
        config_dict['prompt']=project_path('oracle/prompts/mbpp_oracle_prompt.py')
        config_dict['resultpathio']=  project_path('datasets/multiple/mbpp-deepseek-io.jsonl')
        return config_dict


def getarg(config):
    return GetArg(config).write_args(('cpp', 'java', 'lua'))

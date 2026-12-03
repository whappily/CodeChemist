import os
os.environ["CUDA_VISIBLE_DEVICES"] = "0"
import os
from utils.core_utils import import_funs_from_path





def xcodeio(question_id,language,snippet_code,test_cases,codeid):
    testcodefn = import_funs_from_path(f'evaluation/Agnostics/{language}_o.py','testcodefn')    
    out_strs=[]
    for index,in_str in enumerate(test_cases):
        real_output=testcodefn(snippet_code,in_str)
        out_strs.append(real_output)
    return {'id':question_id,'output':{codeid:out_strs}}
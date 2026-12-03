
from utils.core_utils import PROMPT1

# @PROMPT1.register_module(name='mbpp')
def prompt(doc,language):
    a='''Your code should pass these tests:
       {}'''
    return doc['prompt'].strip()+'\n'+a.format("\n".join(doc['tests'][0:2]))
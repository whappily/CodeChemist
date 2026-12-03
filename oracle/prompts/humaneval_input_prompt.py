from selection.common.python import find_deepest_function_calls
def nl2inputs(obj):
    aa,fn=find_deepest_function_calls(obj['example_test'])
    test=''
    inde=0
    if aa==[]:
        inde=0
    else:
        for index,a in enumerate(aa):
            test=test+f'{index}:`{a}`\n'
            inde= inde+1
    for i in range(inde,inde+10):
        test=test+f'{i}:`{fn}(<your code>)`\n'
    nl2test=f'''Given the following problem:
{obj['prompt']}
Please generate 10 diverse and meaningful test case inputs that thoroughly evaluate different aspects of the problem.  
Insert your test case inputs in the parentheses below and return only the code block:
```
{test}
```
'''
    return nl2test




def prompt(obj,language):
    # return nl2code.format(language,obj["prompt"].strip())
    prompt=obj["prompt"].split('Canonical solution below')[0].strip('###\n')
    prompt=prompt.strip().strip('#')
    del obj["prompt"]
    obj["prompt"]=prompt
    
    return nl2inputs(obj)



# doc["prompt"]
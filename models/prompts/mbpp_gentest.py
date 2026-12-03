def nl2inputs(obj):
    fn=obj['name'].split('_',2)[2]
    test=''
    for i in range(0,10):
        test=test+f'{i}:`{fn}(<your code>)`\n'
    nl2test=f'''Given the following problem:
{obj['text']}
Please generate 10 diverse and meaningful test case inputs that thoroughly evaluate different aspects of the problem. Return the inputs in the format shown below, without the function code:

return below block
```
{test}
```
'''
    return nl2test




def prompt(obj,language):
    # return nl2code.format(language,obj["prompt"].strip())
    return nl2inputs(obj)


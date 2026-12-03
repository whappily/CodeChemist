
# nl2code='''
# Please continue to complete the function and return all completed code in a codeblock. Here is the given code to do completion:
# ```{}
# {}
# ```
# '''

nl2code='''
Please continue to complete the function and return all completed code in a codeblock. Here is the given code to do completion.
Please return only the code without any other text.
```{}
{}
```
'''



def prompt(obj,language):
    prompt=obj["prompt"].split('Canonical solution below')[0].strip('###\n')
    prompt=prompt.strip().strip('#')
    return nl2code.format(language,obj["prompt"].split('Canonical solution below')[0].strip('#'))


import re

# You will be given a question (problem specification) and will generate a correct {language} program that matches the specification and passes all tests. You will NOT return anything except for the program.
# Question: {obj['question_content']}
# Read the inputs from stdin solve the problem and write the answer to stdout

def prompt(obj,language):
    match = re.search(r"Sample Input 1:(.*?)Sample Output", obj['question_content'], re.S)
    test=''
    if match:
        content = match.group(1).strip()
        test=f"{{caseinput0:`{content}`}}\n"
        # test=f'{'case0'}:{`{content}`\n'
    
    for i in range(1,10):
        test+=f"{{caseinput{i}:`<your test case>`}}\n"
        # test=test+f'case{i}:`<your code>`\n'
    
    mypromp=f''' You will be given a question (problem specification) and will generate 30 diverse and meaningful test case inputs that thoroughly evaluate different aspects of the question.
problem: {obj['question_content']}
Please read the input format carefully, directly return the generated test case, and do not generate code.
```
{test}
```
'''
    return mypromp
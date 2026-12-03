

def prompt(obj,language):
    
#     mypromp=f'''Solve the following programming problem using {language}. Here is the programming problem:
# {obj['question_content']}
# ```{language}

# ```
# '''
    mypromp=f'''"<|im_start|>system
You are a helpful assistant.<|im_end|>
<|im_start|>user
You will be given a question (problem specification) and will generate a correct {language} program that matches the specification and passes all tests. You will NOT return anything except for the program.
Question: {obj['question_content']}
Read the inputs from stdin solve the problem and write the answer to stdout (do not directly test on the sample inputs). Enclose your code within delimiters as follows.
```{language}
# YOUR CODE HERE# 
```
<|im_end|>
<|im_start|>assistant
'''
    return mypromp
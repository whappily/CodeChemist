import re

def nl2inputs(obj):


    
    nl2test=f'''Your task is to generate 5 comprehensive test cases for the following coding problem.
Problem Description:
{obj['question_content']}

Task Requirements:
1. Format: Output a Python list of dictionaries.
2. Structure: Each test case object must have:
   - "input": A str representing the function arguments.
   - "expected_output": A str representing the function output.
3. Coverage:
   - Basic Cases: Standard examples to ensure basic functionality.
   - Edge Cases: Empty inputs, single elements, zeros, negative numbers, maximum/minimum bounds.
   - Tricky Cases: Precision issues (floating point), special characters, formatting traps.
4. Constraints: 
   - Ensure the input size is reasonable for debugging (avoid extremely long strings).
   - Output pure Python list only, no explanations.

Please read the input format carefully, directly return the generated test case, and do not generate code.
Example Output:
[
{{'input': "12\n3 4 5", 'expected_output': "1 4\n1 2 4"}},
{{'input': "72\n3 4 5", 'expected_output': "1 4\n1 2 4"}}
]

'''
    return nl2test




def prompt(obj,language):
    # return nl2code.format(language,obj["prompt"].strip())
    return nl2inputs(obj)
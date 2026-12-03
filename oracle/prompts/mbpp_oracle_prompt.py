def nl2inputs(obj):
    nl2test=f'''Your task is to generate 5 comprehensive test cases for the following coding problem.
Problem Description:
{obj['text']}

Task Requirements:
1. Format: Output a Python list of dictionaries.
2. Structure: Each test case object must have:
    - "input": A dictionary or tuple representing the function arguments.
   - "expected_output": The expected return value (can be any valid Python object).
3. Coverage:
   - Basic Cases: Standard examples to ensure basic functionality.
   - Edge Cases: Empty inputs, single elements, zeros, negative numbers, maximum/minimum bounds.
   - Tricky Cases: Precision issues (floating point), special characters, formatting traps.
4. Constraints: 
   - Ensure the input size is reasonable for debugging (avoid extremely long strings).
   - Output pure Python list only, no explanations.

Example Output:
[
{{'input': [10, 20], 'expected_output': 30}},
{{'input': [[1, 2, 3], 0], 'expected_output': True}},
{{'input': [[1, 2, 3], [0,1]], 'expected_output': False}},
]

'''
    return nl2test




def prompt(obj,language):
    # return nl2code.format(language,obj["prompt"].strip())
    return nl2inputs(obj)



# doc["prompt"]
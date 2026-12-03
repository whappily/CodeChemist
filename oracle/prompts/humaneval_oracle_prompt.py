

# Generate a complete set of potential input and output pair as a list to test an AI-generated solution to the coding problem.  Assume input will be used via stdin and output is caputred stdout. Include (1) Edge cases, such as empty string or arrays, (3) Complex and diffucult inputs, but make sure do not include very long inputs. (3) Other ones that can maximize the chance of catching a bug. Do not give anything else than the input output pair. Use the standard Python format.

def nl2inputs(obj):
    nl2test=f'''Your task is to generate 10 comprehensive test cases for the following coding problem.
Problem Description:
{obj['prompt']}

Task Requirements:
1. Format: Output a RAW Python list of dictionaries.
2. Structure: Each test case object must have:
    - "input": A tuple representing the function arguments.
    - "expected_output": The expected return value (can be any valid Python object).
3. Coverage:
   - Basic Cases: Standard examples to ensure basic functionality.
   - Edge Cases: Empty inputs, single elements, zeros, negative numbers, maximum/minimum bounds.
   - Tricky Cases: Precision issues (floating point), special characters, formatting traps.
4. Constraints: 
   - avoid extremely long strings.
   - Output pure RAW Python list only, no explanations.

Example Output:
[
{{'input': [10, 20], 'expected_output': 30}},
{{'input': [[1, 2, 3], [0,1]], 'expected_output': False}}
]
'''
    return nl2test


def prompt(obj,language):
    prompt=obj["prompt"].split('Canonical solution below')[0].strip('###\n')
    prompt=prompt.split('>>>',1)[0]
    del obj["prompt"]
    obj["prompt"]=prompt

    return nl2inputs(obj)
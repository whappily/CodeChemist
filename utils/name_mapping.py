import json
import re
import dspy
from collections.abc import Iterable

def smart_print(data):
    # 1. 字符串：直接打印 (必须最先判断，防止进入 Iterable)
    if isinstance(data, str):
        print(data)
        return

    # 2. 数字：特殊格式 <n> (排除 bool)
    if isinstance(data, (int, float)) and not isinstance(data, bool):
        print(f"<N>{data}")
        return

    # 3. None：打印空行或提示
    if data is None:
        print("")
        return

    # 4. 容器 (List, Dict, Tuple等)：递归处理
    if isinstance(data, Iterable):
        if isinstance(data, dict):
            for k, v in data.items():
                smart_print(k)
                smart_print(v) # 递归调用，保持 v 的原始类型
        else:
            for item in data:
                smart_print(item) # 递归调用
        return
    print(data)





def post_process_code(code):
    code = code.split("</code>")[0]
    code = code.replace("```python", "")
    code = code.split("```")[0]
    code = code.replace("<code>", "")
    # print(f"postprocessed code: {code}")
    return code





name_map = {
        "4o-mini": 'openai/gpt-4o-mini',
        "4o": 'openai/gpt-4o',
        "o1-mini": 'openai/o1-mini',
        "o1": 'openai/o1-preview',
        "o3-mini": 'openai/o3-mini',
        "o1-preview": 'openai/o1-preview',
        "qwen7b": 'Qwen/Qwen2.5-Coder-7B-Instruct',
        "qwen32b": 'Qwen/Qwen2.5-Coder-32B-Instruct',
}

def post_process_tests_inputs(raw_text, is_stdin):
    # raw_text = raw_text.strip().strip("```json").strip("```").strip() # raw_text.strip()
    print('--------------')
    print(raw_text)
    if is_stdin: 
        blocks = raw_text.split("Input:")

        formatted_tests = []

        for block in blocks:
            if not block.strip():
                continue

            input_output = block.split("Output:")

            if len(input_output) == 2:
                input_value = input_output[0].strip()
                output_value = input_output[1].strip()

                formatted_tests.append(
                    {
                        "input": input_value + "\n",
                        "output": output_value + "\n",
                        "testtype": "stdin",
                    }
                )
        return formatted_tests 
    else:
        # Step 1: Clean the input string by removing surrounding markdown syntax and extra spaces
        cleaned_string = raw_text.strip().strip("```json").strip("```").strip()

        # Step 2: Check if it's a JSON array
        if cleaned_string.startswith("[") and cleaned_string.endswith("]"):
            test_cases = json.loads(cleaned_string)
            for test_case in test_cases:
                test_case["testtype"] = "functional"
            return test_cases

        # Step 3: Handle cases where multiple JSON objects are concatenated without commas
        else:
            # Use regex to separate JSON objects by detecting patterns starting with {"input": and ending with the last }
            json_pattern = re.compile(r'(\{"input":.*?"output":.*?\})', re.DOTALL)
            matches = json_pattern.findall(cleaned_string)

            if matches:
                # Combine matches into a valid JSON array by inserting commas between objects
                json_array_string = "[" + ",".join(matches) + "]"
                try:
                    test_cases = json.loads(json_array_string)
                    for test_case in test_cases:
                        test_case[
                            "testtype"
                        ] = "functional"  # Add 'testtype' for each test case
                    return test_cases
                except json.JSONDecodeError as e:
                    print(f"Error parsing concatenated JSON: {e}")

            # If no matches are found, fall back to line-by-line parsing
            cleaned_lines = cleaned_string.split("\n")
            if test_cases == None:
                test_cases = []
            for line in cleaned_lines:
                try:
                    test_case = json.loads(line)
                    test_case["testtype"] = "functional"
                    test_cases.append(test_case)
                except json.JSONDecodeError as e:
                    print(f"Error parsing JSON line: {e}")
                    with open("DEBUG NOT JSON RETURN TEST.txt", "a") as log_file:
                        log_file.write(f"{line}\n")
                    continue

            return test_cases


def post_process_tests_inputs0(raw_text, is_stdin=False):
    
    raw_text = raw_text.strip().strip("```json").strip("```").strip() # raw_text.strip()
    # print(raw_text)
    if is_stdin: 
        blocks = raw_text.split("Input:")

        formatted_tests = []

        for block in blocks:
            if not block.strip():
                continue

            input_output = block.split("Output:")

            if len(input_output) == 2:
                input_value = input_output[0].strip()
                output_value = input_output[1].strip()

                formatted_tests.append(
                    {
                        "input": input_value + "\n",
                        "output": output_value + "\n",
                        "testtype": "stdin",
                    }
                )
        return formatted_tests 
    else:
        # Step 1: Clean the input string by removing surrounding markdown syntax and extra spaces
        cleaned_string = raw_text.strip().strip("```json").strip("```").strip()

        # Step 2: Check if it's a JSON array
        if cleaned_string.startswith("[") and cleaned_string.endswith("]"):
            test_cases = json.loads(cleaned_string)
            for test_case in test_cases:
                test_case["testtype"] = "functional"
            return test_cases

        # Step 3: Handle cases where multiple JSON objects are concatenated without commas
        else:
            # Use regex to separate JSON objects by detecting patterns starting with {"input": and ending with the last }
            json_pattern = re.compile(r'(\{"input":.*?"output":.*?\})', re.DOTALL)
            matches = json_pattern.findall(cleaned_string)

            if matches:
                # Combine matches into a valid JSON array by inserting commas between objects
                json_array_string = "[" + ",".join(matches) + "]"
                try:
                    test_cases = json.loads(json_array_string)
                    for test_case in test_cases:
                        test_case[
                            "testtype"
                        ] = "functional"  # Add 'testtype' for each test case
                    return test_cases
                except json.JSONDecodeError as e:
                    print(f"Error parsing concatenated JSON: {e}")

            # If no matches are found, fall back to line-by-line parsing
            cleaned_lines = cleaned_string.split("\n")
            if test_cases == None:
                test_cases = []
            for line in cleaned_lines:
                try:
                    test_case = json.loads(line)
                    test_case["testtype"] = "functional"
                    test_cases.append(test_case)
                except json.JSONDecodeError as e:
                    print(f"Error parsing JSON line: {e}")
                    with open("DEBUG NOT JSON RETURN TEST.txt", "a") as log_file:
                        log_file.write(f"{line}\n")
                    continue

            return test_cases
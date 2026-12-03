import json
import re 

# 
def cleangentest1(raw_text):
    cleaned_string = raw_text.strip().strip("```json").strip("```").strip()
    pattern = r':(.*?)}'
    matches = re.findall(pattern, cleaned_string, re.DOTALL)  # re.DOTALL 允许匹配换行符
    cases=[]
    for match in matches:
        cases.append({'input':match.strip()})
    return cases
def cleangentest2(raw_text):
    cleaned_string = raw_text.strip().strip("```json").strip("```").strip()
    # pattern = pattern = r'"input":\s*\((.*?)\)'
    pattern=r'"input":\s*"([^"]*)"'
    matches = re.findall(pattern, cleaned_string, re.DOTALL)  # re.DOTALL 允许匹配换行符
    cases=[]
    for match in matches:
        cases.append({'input':match.strip()})
    return cases
    
    
    # if cleaned_string.startswith("[") and cleaned_string.endswith("]"):
    #     cases=[]
    #     try:
    #         test_cases = json.loads(cleaned_string)
    #         for test_case in test_cases:
    #             cases.append(test_case['input'])
    #         return cases
    #     except:
    #         return []
    # else:
    # pattern = r'"input":\s*\((.*?)\)'
    # pattern=r'input":\s*"([^"]*)'
    # matches = re.findall(pattern, cleaned_string)
    # # 输出匹配到的结果
    # cases=[]
    # for match in matches:
    #     cases.append({'input':f'{match}'})
    # return cases
        



def cleangentest(raw_text):
    cleaned_string = raw_text.strip().strip("```json").strip("```").strip()
    if cleaned_string.startswith("[") and cleaned_string.endswith("]"):
        cases=[]
        test_cases = json.loads(cleaned_string)
        for test_case in test_cases:
            cases.append(test_case['input'])
        return cases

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
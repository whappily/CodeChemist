import json
from utils.project_paths import project_path
import re
from utils.core_utils import IMPORT_HELPER

import os



def livecodefilter(markdown, item,languge):
    # code1=extract_code(code)
    """
    Extracts the first markdown block of code from markdown.

    Strips away the language tag on the first line if present. Supports markdown
    that has several code blocks (just returns the first).
    """
    if markdown is None:
        return None
    # Find the first code block
    code_block_start = markdown.find("```")
    if code_block_start == -1:
        # Assume that the whole string is code.
        return markdown

    # Skip past the opening ```
    code_start = code_block_start + 3

    # Find the end of this code block
    code_block_end = markdown.find("```", code_start)
    if code_block_end == -1:
        return None

    # Extract the code between the markers
    code = markdown[code_start:code_block_end].strip()

    if "# Example usage:" in code:
        code = code.split("# Example usage:")[0]

    # Remove language tag if present on first line
    first_newline = code.find("\n")
    if first_newline > 0:
        # Consider the case where the block begins with "```python\n...". In this
        # case, code would already be "python\n..." and first_newline would be 7.
        # Thus first_newline + 1 is the index of "...".
        code = code[first_newline + 1 :]
    code=code.replace('# YOUR CODE HERE#','')
    code=code.strip()
    if code:
        return code
    else:
        return markdown


def filterfnc(gencode, cppitem,language):
    if language=='test':
        gencode=extract_code(gencode)
    else:
        try:
            gencode=extract_func(gencode, cppitem, language)
        except:
            gencode=extract_code(gencode)
    return gencode






def extract_code(text) -> str:
    code_block_pattern = re.compile(rf"```.*?\n(.*?)```", re.DOTALL)
    code_block = code_block_pattern.search(text)
    if code_block is not None:
        code= code_block.group(1)
    else:
        code= text
    if "```" in code:
        code = code.replace("```", "")
    if not code:
        return text
    return code

def javacodefilt(code,n=1):
    code=code.rsplit('}',2)[0]
    if 'class Solution {' in code:
        code=code.rsplit('}',1)[0]
    
    # try:
    #     code='class Problem'+code.split('class Problem',1)[1]
    # except:
    code=code.split('public static void main')[0]
    return code



#  code=code.rstrip(' \n}')
#             try:
#                 code='class Problem'+code.split('class Problem')[1]
#             except:
#                 code='class'+code.split('class',1)[1]

#             test_set_up =''
#             for s in IMPORT_HELPER["java"]:
#                 if s not in code:
#                     test_set_up += s + "\n"
#             test=testscode
#             test_string=test_set_up+f"{code.replace('class Problem',f'class Main_{codeid}')}\n{test}"  


def javacodefilts(javacode,javatest,tmp,task_id,codeid,testid):
    
    java_testcode=process_test(javacode, javatest, 'java', codeid)
    
    # java_testcode=f"{javacode}\n{javatest}"
    
    tmp_dir = os.path.join(tmp, f"{task_id}_{codeid}")
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir,exist_ok=True)
    name=os.path.join(tmp_dir,f'Main_{testid}.java')
    open(name, 'w').write(java_testcode)
    args=(task_id,codeid,name,'java',tmp_dir,f'Main_{testid}',10)
    return args


def process_test(code, testscode, language_type, codeid):
    setup = "".join(f"{line}\n" for line in IMPORT_HELPER.get(language_type, ()) if line not in code)
    if language_type == "cpp":
        code = code.rsplit("}", 1)[0].rsplit("int main()", 1)[0]
    elif language_type == "java":
        code = javacodefilt(code, 1).replace("class Problem", f"class Main_{codeid}")
    elif language_type == "rust":
        code = code.split("fn main()", 1)[0]
        testscode = testscode.lstrip(" }")
    elif language_type == "lua":
        code = code.split("-- Test function", 1)[0].split("print", 1)[0]
        luaunit = project_path("datasets", "luaunit", "luaunit.lua")
        testscode = testscode.replace("require('luaunit')", f"dofile({json.dumps(luaunit)})\n")
        setup = ""
    return f"{setup}{code}\n{testscode}"


def remove_nth_from_last_brace(code, n=1, ch="}"):
    brace_count = 0
    code_lines = code.split("\n")
    index = 0
    for i in range(len(code_lines) - 1, -1, -1):
        if code_lines[i].strip() == ch:
            brace_count += 1
            index = i
            if brace_count == n:
                return "\n".join(code_lines[:i])
                # return code[:i] + code[i+1: ]
    return "\n".join(code_lines[:index])







def extract_func(text, job, language):
    if text==None:
        return ''
    if language == "py" or language == "python":  # python
        def extract_python_code(text) -> str:
            code_block_pattern = re.compile(rf"```.*?\n(.*?)```", re.DOTALL)
            code_block = code_block_pattern.search(text)
            if code_block is not None:
                return code_block.group(1)
            else:
                return text
        code = extract_python_code(text)
        if "```" in code:
           code = code.replace("```", "")
        func_name = None
        # if "name" in job:
        #     func_name = "_".join(job["name"].split("_")[2:])
        # elif "test" in job:
        #     func_name = re.search(r"assert (.*?)\(.*?\)", job["test"]).group(1)   
        # if func_name is not None and func_name not in code:
        #     code = job["prompt"] + code
        code = "\n".join(IMPORT_HELPER["python"]) + "\n" + code
    elif language == "java":
        try:
            text=text.split('class Solution {')[1]
        except:
            pass
        # return text
        
        def extract_java_code(text) -> str:
            code_block = re.search(rf"```.*?\n(.*?)```", text, flags=re.DOTALL)
            if code_block is None:
                return text
            else:
                return code_block.group(1)
           
        code = extract_java_code(text+'```')
        if "```" in code:
            code = code.replace("```", "")
        if "class Solution" not in code:
            code = "class Solution {\n  " + code +"}"
        code = code.replace("public class Solution", "class Solution")
        # #func_lines = [line for line in code.split("\n") if line.strip()]
        def remove_main(code):
            code_lines = code.split("\n")
            stack = []
            start = -1
            end = -1
            for i in range(0, len(code_lines)):
                if "public static void main" in code_lines[i]:
                    start = i
                if start >= 0:
                    for c in code_lines[i]:
                        if c == "{":
                            stack.append("{")
                        elif c == "}":
                            stack.pop()
                            if len(stack) == 0 and start >= 0:
                                end = i
                                return "\n".join(code_lines[:start] + code_lines[end + 1 :])
            return code
        if "public static void main" in code:
            code = remove_main(code)
        code = "\n".join(IMPORT_HELPER["java"]) + "\n" + code
    elif language == "cpp":
        def extract_func_cpp(code, key_line=""):
            stack = []
            found = False
            func_code = ""
            lines = code.splitlines()
            for line in lines:
                if line.startswith("#include"): #remove using namespace
                    func_code += line + "\n"
                if key_line in line:
                    found = True
                if found:
                    for char in line:
                        if char == "{":
                            stack.append(char)
                        elif char == "}":
                            if stack:
                                stack.pop()
                            if not stack:
                                func_code += line + "\n"
                                return func_code
                    func_code += line + "\n"
            return ""
        def extract_cpp_code(text, job) -> str:            
            if re.search(rf"```.*?\n(.*?)```", text, flags=re.DOTALL) is not None:
                code = re.search(rf"```.*?\n(.*?)```", text, flags=re.DOTALL).group(1)
            else:
                code = text
            func_signature = re.search(r"(\S+?\s+?\w+?\s*?)\(.*?\)\s*?\{\n", job["prompt"], flags=re.MULTILINE)
            if func_signature is not None:
                func_signature = func_signature.group(1).strip()
            else:
                print(job["prompt"])
            if code is not None and func_signature not in code:
                code = job["prompt"] + code
            extracted_code = extract_func_cpp(code, key_line = func_signature)
            if extracted_code == "":
                extracted_code = extract_func_cpp(code, key_line = func_signature.split(" ")[1])
            return extracted_code
        def extract_code_snippet(text, job):
            if re.search(rf"```.*?\n(.*?)```", text, flags=re.DOTALL) is not None:
                code = re.search(rf"```.*?\n(.*?)```", text, flags=re.DOTALL).group(1)
            else:
                code = text
            return code
        
        def remove_main(code):
            code_lines = code.split("\n")
            stack = []
            start = -1
            end = -1
            for i in range(0, len(code_lines)):
                if "main()" in code_lines[i]:
                    start = i
                if start >= 0:
                    for c in code_lines[i]:
                        if c == "{":
                            stack.append("{")
                        elif c == "}":
                            stack.pop()
                            if len(stack) == 0 and start >= 0:
                                end = i
                                return "\n".join(code_lines[:start] + code_lines[end + 1 :])
        use_rule = False
        if use_rule:
            code = extract_cpp_code(text, job)
        else:
            code = extract_code_snippet(text, job)
            if "main()" in code:
                code = remove_main(code)

        test_set_up = ""
        for s in IMPORT_HELPER["cpp"]:
            try:
                if s not in code:
                    test_set_up += s + "\n"
            except:
                pass
        try:
            code = test_set_up + "\n" + code + "\n"
        except:
            pass
        code = remove_nth_from_last_brace(code, n=1, ch="}")+'\n}'   
    else:
        code=extract_code(text)
        return code
    return code


    # elif language == "go":
    #     def extract_go_code(text) -> str:
    #         code_block_pattern = re.compile(rf"```.*?\n(.*?)```", re.DOTALL)
    #         code_block = code_block_pattern.search(text)
    #         if code_block is not None:
    #             return code_block.group(1)
    #         else:
    #             return text
    #     code = extract_go_code(text)
    #     # func_name = re.search(r"candidate := (.*?)\n", job["test"], flags=re.DOTALL).group(1)
    #     # if f"func {func_name}" not in code:
    #     #     code = job["prompt"] + code

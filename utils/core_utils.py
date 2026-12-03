import jsonlines
import tqdm
import json
import os
import importlib
from mmengine.registry import Registry
import sys
import re
import os
import subprocess
import time
import logging
import numpy as np
import ast
from tree_sitter_language_pack import get_parser
from threading import Thread
from typing import *
import itertools
import pandas as pd
import glob

PROMPT1 = Registry('prompt1')
PROMPT = Registry('prompt')
CHAT_FORMAT = Registry('chat_format')
MOUDLE = Registry('moudle')
DATASET = Registry('dataset')
EVALUATION = Registry('evaluation')







def estimate_pass_at_k(
        num_samples: Union[int, List[int], np.ndarray],
        num_correct: Union[List[int], np.ndarray],
        k: int
) -> np.ndarray:
    """
    Estimates pass@k of each problem and returns them in an array.
    """

    def estimator(n: int, c: int, k: int) -> float:
        """
        Calculates 1 - comb(n - c, k) / comb(n, k).
        """
        if n - c < k:
            return 1.0
        return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))

    if isinstance(num_samples, int):
        num_samples_it = itertools.repeat(num_samples, len(num_correct))
    else:
        assert len(num_samples) == len(num_correct)
        num_samples_it = iter(num_samples)

    return np.array([estimator(int(n), int(c), k) for n, c in zip(num_samples_it, num_correct)])



def pass_at_k(totals,corrects,correctsitem,ks=[1, 5, 10]):
    totals = np.array(totals)
    corrects = np.array(corrects)
    pass_at_k = {f"pass@{k}": estimate_pass_at_k(totals, corrects, k).mean()
                    for k in ks if (totals >= k).all()}
    logger.info(pass_at_k)
    nums=[]
    for num in pass_at_k.values():
        nums.append(round(num, 4))
    logger.info(nums)
    logger.info({'corrects':correctsitem})
    logger.info("Evaluation finished.")



def get_pyfncode(source_code):
    parser = get_parser('python')
    tree = parser.parse(bytes(source_code, 'utf8'))
    # 获取语法树的根节点
    code0=''
    root_node = tree.root_node
    for child in root_node.children:
        if child.type in ['import_statement','import_from_statement','function_definition']:
            code0=code0+child.text.decode()+'\n'
    if code0=='':
        return source_code
    return code0
def get_coroppfncode(source_code):
    parser = get_parser('cpp')
    tree = parser.parse(bytes(source_code, 'utf8'))
    # 获取语法树的根节点
    code0=''
    root_node = tree.root_node
    for child in root_node.children:
        # print(child.type,child.text.decode())
        if child.type in ['function_definition']:
            return source_code[0:child.start_byte]
                # code0=code0+child.text.decode()+'\n'
        # if child.type=='function_definition':
        #     for child0 in child.children:
        #         if child0.type=='function_declarator':
        #             for child1 in child0.children:
        #                 if child1.type=='identifier' and child1.text.decode()==cppfnname:
        #                     return code0+'\n'+child1.parent.parent.text.decode()
    if code0=='':
        return source_code
    return code0

def import_funs_from_path(path,fnname='getarg'):
    """从给定的 path 中导入函数"""
    module_name = os.path.splitext(os.path.basename(path))[0]
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    if not hasattr(module, fnname):
        raise AttributeError(fnname)
    return getattr(module, fnname)

class ThreadWithReturnValue(Thread):
    def run(self):
        if self._target is not None:
            self._return = self._target(*self._args, **self._kwargs)

    def join(self):
        super().join()
        return self._return

def cpptestsgen1(fnname,ins,ous,out_type):
    issame1=None
    issame0='''
    if (a.size()!=b.size()) return false;
        for (int i=0;i<a.size();i++)
        {
        if (a[i]!=b[i]) return false;
        }
    return true;
'''
    if out_type[0]=='boost::any':
        if "." in ous:
            oustype='double'
        else:
            oustype='int'
        return f'''
#include <map>
#undef NDEBUG
#include<assert.h>
int main(){{
    assert (boost::any_cast<{oustype}>({fnname}({ins}))=={ous});
}}
'''
    if out_type[0] in['vector<string>','vector<int>','vector<float>','vector<vector<int>>']:
        issame1=f'''
bool issame({out_type[0]} a,{out_type[0]}b){{
   {issame0}
}}
''' 
    elif out_type[0] in ['map<char,int>']:
        issame1=f'''
bool issame(map<char,int> a,map<char,int> b){{
    if (a.size()!=b.size()) return false;
    map <char,int>::iterator it;
    for (it=a.begin();it!=a.end();it++)
    {{
        char w1=it->first;
        int w2=it->second;
        if (b.find(w1)==b.end()) return false;
        if (b[w1]!=w2) return false;
    }}
    return true;
}}
'''
    if issame1==None:
       statment=f'''
#include <map>
#undef NDEBUG
#include<assert.h>
int main(){{
    assert ({fnname}({ins})=={ous});
}}
'''
    else:
        statment=f'''
#include <map>
#undef NDEBUG
#include<assert.h>
{issame1}
int main(){{
    assert (issame({fnname}({ins}),{ous}));
}}
'''        
    return statment



def cpptestsgen(cpp_code,ins,ous):
    parser = get_parser('cpp')
    # 解析 C++ 代码
    tree = parser.parse(bytes(cpp_code, 'utf8'))

    # 获取语法树的根节点
    root_node = tree.root_node

    # 变量存储第一个 assert 语句和所有的函数调用
    first_assert = None
    call_expressions = []

    # 深度优先遍历函数
    def dfs(node, code, depth):
        nonlocal first_assert
        # 寻找第一个 assert 语句
        if node.type == 'call_expression':
            for child in node.children:
                if child.type == 'identifier' and code[child.start_byte:child.end_byte] == 'assert' and first_assert == None:
                    first_assert = node  # 找到第一个 assert 语句
                    break
        for child in node.children:
            dfs(child, code, depth + 1)
    call_expressions = []
    def dfs2(node, code, depth):
        # 如果是 call_expression 类型的节点，记录该节点和深度
        if node==None:
            return
        if node.type == 'call_expression':
            call_expressions.append((depth, node))

        # 遍历子节点
        for child in node.children:
            dfs2(child, code, depth + 1)
    dfs(root_node, cpp_code, 0)
    dfs2(first_assert,cpp_code, 0)

    if len(call_expressions) >= 2:
        # 按深度排序，深度最大的是最深的
        call_expressions.sort(reverse=True, key=lambda x: x[0])
        deepest = call_expressions[0][1]
        second_deepest = call_expressions[1][1]

   
    for child in deepest.children:
        if child.type=='argument_list':
            state1=cpp_code[deepest.start_byte:child.start_byte]+f'({ins})'+cpp_code[child.end_byte:deepest.end_byte]
            break
    second_deepestc=second_deepest.children
    if second_deepestc[0].text.decode()=='assert':
        state2=state1+'=='+f'{ous}'
    elif second_deepestc[0].text.decode()=='abs':
        state2=f'abs({state1})'+'=='+f'{ous}'
    else:
        state2=second_deepestc[0].text.decode()+'('+state1+f',{ous})'

    statment=f'''
    assert ({state2});'''
    code=cpp_code[0:first_assert.start_byte]+statment+'\n}'
    return code




def translate_expr(translator, py_expr: ast.AST):
    """
    Translates a Python expression to Language L.
    """
    match py_expr:
        case ast.Constant(value=s):
            return translator.gen_literal(s)
        case ast.UnaryOp(op=ast.USub(), operand=ast.Constant(value=n)) if type(3) in [int, float]:
            return translator.gen_literal(-n)
        case ast.Name(id):
            return translator.gen_var(id)
        case ast.List(elts=elts):
            return translator.gen_list([translate_expr(translator, e) for e in elts])
        case ast.Tuple(elts=elts):
            return translator.gen_tuple([translate_expr(translator, e) for e in elts])
        case ast.Set(elts=elts):
            return translator.gen_set([translate_expr(translator, e) for e in elts])
        case ast.Dict(keys=keys, values=values):
            return translator.gen_dict(
                [translate_expr(translator, e) for e in keys],
                [translate_expr(translator, e) for e in values],
            )
        case ast.Call(func, args):
            return translator.gen_call(
                translate_expr(translator, func),
                [translate_expr(translator, a) for a in args],
            )
        case _other:
            # print("OMFG" + py_expr)
            raise Exception(f"Unhandled expression: {py_expr}")





# def auto_import():
#     caller_frame = sys._getframe(1)
#     package_name = caller_frame.f_globals["__name__"]
#     package_path = caller_frame.f_globals["__path__"][0]

#     for filename in os.listdir(package_path):
#         if filename.endswith(".py") and filename != "__init__.py":
#             module_name = filename[:-3]  # 去掉 .py
#             full_module_name = f"{package_name}.{module_name}"
#             try:
#                 importlib.import_module(full_module_name)
#             except Exception as e:
#                 print(f"[auto_import] Failed to import {full_module_name}: {e}")
                

def estimator(n: int, c: int, k: int) -> float:
    """
    Calculates 1 - comb(n - c, k) / comb(n, k).
    """
    if n - c < k:
        return 1.0
    return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))




IMPORT_HELPER = {
    "python": [
        "import math",
        "import re",
        "import sys",
        "import copy",
        "import datetime",
        "import itertools",
        "import collections",
        "import heapq",
        "import statistics",
        "import functools",
        "import hashlib",
        "import numpy",
        "import numpy as np",
        "import string",
        "from typing import *",
        "from collections import *",
    ],
    "go": [
        "math",
        "strings",
        "fmt",
        "strconv",
        "time",
        "bytes",
        "regexp",
        "sort",
        "math/rand",
        "crypto/md5",
    ],
    "cpp": [
       "using namespace std;",
        "#include<optional>",
        "#include<cassert>",
        "#include<stdlib.h>",
        "#include<algorithm>",
        "#include<cmath>",
        "#include<math.h>",
        "#include<numeric>",
        "#include<stdio.h>",
        "#include<vector>",
        "#include<set>",
        "#include<map>",
        "#include<queue>",
        "#include<stack>",
        "#include<list>",
        "#include<deque>",
        "#include<boost/any.hpp>",
        "#include<string>",
        "#include<climits>",
        "#include<cstring>",
        "#include<iostream>",
        "#include<sstream>",
        "#include<fstream>",
        "#include <tuple>",
    ],
    "java": [
        "import java.util.*;",
        "import java.lang.reflect.*;",
        "import org.javatuples.*;",
        "import java.security.*;",
        "import java.math.*;",
        "import java.io.*;",
        "import java.util.stream.*;",
        "import java.lang.reflect.Array;",
        "import java.util.Map;",
        "import java.util.Collection;"
    ],
    "cs": [
        "using System;",
        "using System.Numerics;",
        "using System.Diagnostics;",
        "using System.Collections.Generic;",
        "using System.Linq;",
        "using System.Text;",
        "using System.Security.Cryptography;",
        "using System.Collections.Generic;",
    ],
    "lua":[
        
    ]
}




# def read_jsonl_batches(file_name, batch_size=32,max_sentence=None):
#     batch = []
#     with jsonlines.open(file_name) as f:
#         for i, obj in enumerate(f):
#             if max_sentence is not None and i >= max_sentence:
#                 return data
#             batch.append(obj)
#             if len(batch) == batch_size:
#                 yield batch
#                 batch = []
#         if batch:
#             yield batch




def read_json_batch1(file_name, batch_size=32,idrange=None,skprange=None):
    types=file_name.split('.')[1]
    
    if types=='json':
        with open(file_name, "r") as f:
            cache = json.load(f)
        return cache
    else:
        batch = []
        with jsonlines.open(file_name, "r") as r:
            for i, obj in tqdm.tqdm(enumerate(r)):
                # taskid=int(obj['name'].split('_')[1])'
                taskid=int(obj['task_id'])
                if skprange!=None and taskid in skprange:
                    continue
                if idrange==None or taskid in range(idrange[0],idrange[1]):
                    batch.append(obj)
                    if len(batch) == batch_size:
                        yield batch
                        batch = []
            if batch:
                yield batch

def read_json_batch(file_name, batch_size=32,idrange=None,skprange=None):
    types=file_name.split('.')[1]
    if types=='json':
        with open(file_name, "r") as f:
            cache = json.load(f)
        return cache
    else:
        batch = []
        with jsonlines.open(file_name, "r") as r:
            for i, obj in tqdm.tqdm(enumerate(r)):
                if skprange!=None and i in skprange:
                    continue
                if idrange==None or i in range(idrange[0],idrange[1]+1):
                    
                   
                    batch.append(obj)
                    if len(batch) == batch_size:
                        yield batch
                        batch = []
            if batch:
                yield batch





def read_json(file_name, max_sentence=None):
    types=file_name.split('.')[1]
    if types=='json':
        with open(file_name, "r") as f:
            cache = json.load(f)
        return cache
    else:
        data = []
        with jsonlines.open(file_name, "r") as r:
            for i, obj in tqdm.tqdm(enumerate(r)):
                if max_sentence is not None and i >= max_sentence:
                    return data
                data.append(obj)
        return data
def write_jsonl_file(objs, path, chunk_size = 1):
    with jsonlines.open(path, "w", flush=True) as w:
        for i in tqdm.tqdm(range(0, len(objs), chunk_size)):
            w.write_all(objs[i: i + chunk_size])

def write_jsonls(path,array,flag='a'):
    with jsonlines.open(path, flag) as f:
        # w.write(obj)
        for item in array:
            f.write(item)
def write_jsonl(path,obj,flag='a'):
    with jsonlines.open(path, flag) as f:
        f.write(obj)

            
# 定义一个函数，将JSONL内容转换为Markdown格式
def jsonl_to_markdown(jsonl_file):
    # 打开并读取JSONL文件
    with open(jsonl_file, 'r') as f:
        # 读取所有行并将其解析为JSON对象
        data = [json.loads(line) for line in f]

    # 创建Markdown格式内容
    markdown = ""
    
    for item in data:
        markdown += "### Item\n"
        for key, value in item.items():
            markdown += f"- **{key}**: {value}\n"
        markdown += "\n"
    
    output_file=jsonl_file.split('.')[0]+".md"
    with open(output_file, 'w') as f:
       f.write(markdown )
       
def writelog(generated_objs,generation_path):
    write_jsonl_file(generated_objs, generation_path)
    jsonl_to_markdown(generation_path)

class PromptConstants:
    SYSTEM_MESSAGE_GENERIC = f"You are an expert Python programmer. You will be given a question (problem specification) and will generate a correct Python program that matches the specification and passes all tests. You will NOT return anything except for the program."

    SYSTEM_MESSAGE_DEEPSEEK = f"You are an AI programming assistant, utilizing the DeepSeek Coder model, developed by DeepSeek Company, and you answer questions related to computer science."

    SYSTEM_MESSAGE_CODEQWEN = f"<|im_start|>system\nYou are a helpful assistant.<|im_end|>\n<|im_start|>user"

    SYSTEM_MESSAGE_MAGIC = f"You are an exceptionally intelligent coding assistant that consistently delivers accurate and reliable responses to user instructions.\n\n@@ Instruction\n"

    SYSTEM_MESSAGE_WIZARD = "Below is an instruction that describes a task. Write a response that appropriately completes the request."

    SYSTEM_MESSAGE_PHIND = f"""You are an expert Python programmer. You will be given a question (problem specification) and will generate a correct Python program that matches the specification and passes all tests. You will NOT return anything except for the program. Put your fixed program within code delimiters, for example: 
```python 
# YOUR CODE HERE
```"""

    FORMATTING_MESSAGE_WITH_STARTER_CODE = "You will use the following starter code to write the solution to the problem and enclose your code within delimiters."

    FORMATTING_WITHOUT_STARTER_CODE = "Read the inputs from stdin solve the problem and write the answer to stdout (do not directly test on the sample inputs). Enclose your code within delimiters as follows."
    


class Logger:
    def __init__(self, name, log_level=logging.INFO, log_file=None, log_mode="both", disable_formatter=False):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(log_level)

        self.formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
        
        # Log to console
        if log_mode == "both" or log_mode == "terminal":
            console_handler = logging.StreamHandler()
            if not disable_formatter:
                console_handler.setFormatter(self.formatter)
            self.logger.addHandler(console_handler)

        # Log to file
        if log_file is not None:
            if log_mode == "both" or log_mode == "file":
                file_handler = logging.FileHandler(log_file, mode='a')
                if not disable_formatter:
                    file_handler.setFormatter(self.formatter)
                self.logger.addHandler(file_handler)

    def add_file_handler(self, file_name,mode='w'):
        
        file_handler = logging.FileHandler(file_name, mode='w')
        file_handler.setFormatter(self.formatter)
        self.logger.addHandler(file_handler)
    def switch_log_file(self, new_log_file, mode='a'):
        """手动切换日志文件"""
        # 移除现有的文件处理器
        for handler in self.logger.handlers:
            if isinstance(handler, logging.FileHandler):
                self.logger.removeHandler(handler)

        # 添加新的文件处理器
        new_file_handler = logging.FileHandler(new_log_file, mode=mode)
        new_file_handler.setFormatter(self.formatter)
        self.logger.addHandler(new_file_handler)

    def debug(self, message):
        self.logger.debug(message)

    def info(self, message):
        self.logger.info(message)

    def warning(self, message):
        self.logger.warning(message)

    def error(self, message):
        self.logger.error(message)

    def critical(self, message):
        self.logger.critical(message)
   
logger = Logger(__name__)
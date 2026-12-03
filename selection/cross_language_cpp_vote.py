from utils.project_paths import project_path
import re
from evaluation.humaneval_runnereval.execution_output import check_correctness_output
from typing import List
from benchmarks.multipl_e.translators.cpp_no_type import Translator
from utils.core_utils import pyexpr2cpp,find_deepest_function_calls,logger
import os
import ast
from tree_sitter_language_pack import get_parser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from mmengine.config import Config
from utils.io_utils import read_jsonl,read_jsonl_batch,write_jsonl
from benchmarks.multipl_e.translators.generic import translate_tests,translate_expr
from selection.vote.cppvote import cppinputsgens0
from collections import defaultdict
# selection/cross_language_cpp.py
import numpy as np
translator=Translator()



def findmax(arrs):
    filtered=[]
    for x in arrs:
        if 'Error' in x or x=='' or x not in ['failed','timed out']:
            continue
        filtered.append(x)
    # print(filtered)
    if filtered==[]:
        return ''
    counter = Counter(filtered)
    most_common = counter.most_common(1)[0]  # 返回格式为 (元素, 次数)
    # print(most_common)
    # assert 0
    return most_common[0]



def extract_fns_from_ast_cpp(source_code):
    parser = get_parser('cpp')
    # 解析 C++ 代码
    tree = parser.parse(bytes(source_code, 'utf8'))
    # 获取语法树的根节点
    root_node = tree.root_node
    outtype=[]
    fn=None
    in_type=[]
    for child in root_node.children:
        
        if child.type=='function_definition':
            for child0 in child.children:
                # print(child0.type,child0.text.decode())
                if child0.type in ['sized_type_specifier','type_identifier','primitive_type','template_type','qualified_identifier']:
                    outtype.append(child0.text.decode())
                if child0.type=='function_declarator':
                    for child1 in child0.children:
                        if child1.type=='identifier':
                            fn=child1.text.decode()
                        if child1.type=='parameter_list':
                            for child2 in child1.children:
                                if child2.type=='parameter_declaration':
                                    for child3 in child2.children:
                                        if child3.type in ['sized_type_specifier','type_identifier','primitive_type','template_type','qualified_identifier']:
                                               in_type.append(child3.text.decode())

    return fn,in_type,outtype





def extract_arguments_from_ast(source_code):
    try:
        parser = get_parser('python')
        # 解析 C++ 代码
        tree = parser.parse(bytes(source_code, 'utf8'))
        # 获取语法树的根节点
        root_node = tree.root_node
        child_node=root_node.children[0].children[0]
        for child in child_node.children:
            if child.type=='argument_list':
                return child.text.decode()
    except:
        if source_code[0]!='(':
            source_code='('+source_code+')'
    return source_code
def extract_backtick_contents(text: str) -> List[str]:
    Ptests=re.findall(r"`(.*?)`", text)
    Ptests = [x for x in Ptests if x != ""]
    return Ptests
def PtestProcess0(example_test,Ptests):
    Ptest=extract_backtick_contents(Ptests)
    if Ptest==[]:
        matches = re.findall(r':(.*?)\n', Ptests, re.DOTALL)  # re.DOTALL 让 . 匹配包括换行符在内的所有字符
        Ptest = [match.strip() for match in matches]
   
    Ptests=[]
    aa,pyfns=find_deepest_function_calls(example_test)
    Ptest=aa+Ptest
    for pte in Ptest:
        if len(pte)<1000:
            Ptests.append(extract_arguments_from_ast(pte))  #提取参数
    return Ptests,pyfns
def cpptestsingen0(fnname,ins):

    statment=f'''
#include <map>
#undef NDEBUG
#include<assert.h>
#include <iostream>
#include <vector>
#include <list>
#include <set>
#include <array>
#include <map>
#include <unordered_map>
#include <unordered_set>
#include <deque>
#include <queue>
#include <stack>
#include <string>
#include <tuple>
#include <optional>
#include <variant>
#include <any>
#include "{project_path('cppout.h')}"

int main(){{
    printContainerLineByLine({fnname}({ins}));
}}
''' 
    return statment

def cppinputsgens(py_ins):
    rsins=''
    for py_in in py_ins:
        if isinstance(py_in, str):
            py_instr=f'''
"{py_in}"
'''           
        else:
            py_instr=f'''
{py_in}
'''
        tests_ast = ast.parse(py_instr).body[0].value
        rsin=translate_expr(translator,tests_ast)[0]
        rsins=rsins+rsin+','
    rsins=rsins[0:-1]
    return rsins

def bestofnitem(cppitem,caseitem,tmp='./tmp'):
    Ptests=caseitem['inputs']
    cppfnname=caseitem['fnname']
    cppfnname,in_type,out_type=extract_fns_from_ast_cpp(cppitem['prompt'])
    cpptests,pyins=cppinputsgens0(Ptests,in_type)  
    # print('Ptests',Ptests)
    # print('pyins----------------',pyins)
    # print(cpptests)
    # assert 0
    assert len(pyins)==len(cpptests)
    # outputss = {codeid: [] for codeid in range(len(cppitem['cppcode']))}
    outputss=[]
    # results = defaultdict(list)
    results=[]
    with ThreadPoolExecutor(max_workers=20) as executor:
        
        for testid,cpptest in enumerate(cpptests):
            # cpptest=cppinputsgens(pins)
            futures=[]
            cppcase=cpptestsingen0(cppfnname,cpptest)
            for codeid,cppcode in enumerate(cppitem['cppcode']):
                cpp_testcode=cppcode+'\n'+cppcase
                tmp_dir = os.path.join(tmp, f"{cppitem['task_id']}")
                if not os.path.exists(tmp_dir):
                    os.makedirs(tmp_dir,exist_ok=True)
                name=f"test_{cppitem['task_id']}_{testid}_{codeid}.cpp"
                name=os.path.join(tmp_dir,name)
                open(name, 'w').write(cpp_testcode)
                args=(name,codeid,cppitem['task_id'],'cpp')
                future = executor.submit(check_correctness_output, *args)
                futures.append(future)
            if len(futures)==0:
                return 0,[]
            
            for future in futures:
                result = future.result()
                results.append(result['result'])
            most_common=findmax(results)
            outputss.append(most_common)
    # print('pyins---------',pyins)
    # print(outputss)
            
    assert len(outputss)==len(pyins)
            

    outdic={'task_id':cppitem['task_id'],"fnname":caseitem['fnname'] ,'inputs':pyins,'outputs': outputss}
    return outdic
    
    
    
    
def bestofns(argsmodel,testcasemodel):
    casedic = {}
    testbenchmark=read_jsonl_batch(testcasemodel['resultpath'],50,'task_id',None)
    for batch in testbenchmark:
        for item in batch:
            casedic[item['task_id']]=item
        del batch
    del testbenchmark

    codebenchmark=read_jsonl(argsmodel['resultpath'],'task_id')
    for cppitem in codebenchmark:
        logger.info('begin')
        if cppitem['task_id'] not in casedic.keys():
            pass
        else:
            outdic=bestofnitem(cppitem,casedic[cppitem['task_id']])
            try:
                write_jsonl(testcasemodel['resultpath'].replace('.jsonl','cpp.jsonl'),outdic)
            except:
                print(outdic)
      
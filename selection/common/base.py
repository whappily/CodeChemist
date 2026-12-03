import re
from typing import List
import ast
from tree_sitter_language_pack import get_parser
from benchmarks.multipl_e.translators.generic import translate_tests
import io, contextlib
from benchmarks.multipl_e.translators.cpp import Translator
from .java import snake_to_camel




def genpytest(Ptest,pyoutput):
    Flag=False
    if "<str>" in pyoutput:
        pyoutput=pyoutput.split('<str>')[1]
        Flag=True
    if Flag:
        return f'''def check(candidate):
    assert candidate{Ptest} == '{pyoutput}'
'''
    else:
        return f'''def check(candidate):
    assert candidate{Ptest} == {pyoutput}
'''




def pytest2xcode(py_tests,py_prompt,translator,language):
    node = ast.parse(py_prompt)
    promptnode=node.body[0]
    translator.prompt_node=promptnode
    
    if language=='java':
        if promptnode.name in ['has_close_elements']:
            translator.entry_point='hasCloseElements'
        else:
            translator.entry_point=snake_to_camel(promptnode.name)
    else:
        translator.entry_point=promptnode.name
    entry_point=translator.entry_point
    
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        try:
            tests_ast = ast.parse(py_tests)
        except Exception:
            return None
        try:
            testcode=translate_tests(translator,tests_ast,entry_point)
        except:
            return None
    return entry_point,testcode






def extract_after_delimiter(text):
    """
    提取字符串中第一个点号(.)或冒号(:/：)之后的内容
    如果未找到分隔符，返回空字符串
    """
    # 匹配第一个出现的分隔符：. 或 : 或 ：
    match = re.search(r'[.:]', text)
    if match:
        # 返回分隔符之后的所有内容
        return text[match.end():]
    return ""




def testgens(tests,outputs):
    testgen=f'''
tests={tests}
outputs={outputs}
def check(tests,outputs):
    right=0
    for test,output in zip(tests,outputs):
        code=test+'=='+output
        if(eval(code)):
            right=right+1
    return right/len(tests)
print(check(tests,outputs))
'''
    return testgen

translator=Translator()


def extract_fns_from_ast(source_code):
    parser = get_parser('python')
    # 解析 C++ 代码
    tree = parser.parse(bytes(source_code, 'utf8'))
    # 获取语法树的根节点
    root_node = tree.root_node
    for child in root_node.children:
        
        if child.type=='function_definition':
            for child0 in child.children:
                if child0.type=='identifier':
                    return child0.text.decode()
    return source_code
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


# python元组转成cpp
# def py2cpptuple():
    

def cpptestgens(tests,outputs,in_types,out_type):
    # print(outputs)
    cpptests=[]
    cppoutputs=[]
    flag=False
    for i,(test,output) in enumerate(zip(tests,outputs)):
        flag=False
        if '<str>' in output:
            outputs=output.split('<str>')[1]
       
        test=test[0:-1]+',)'
        test2=[]
        # print(test)
        try:
            test = ast.literal_eval(test)
        except:
            continue
        for test0,in_type in zip(test,in_types):
            match in_type:
                case "int":
                    try:
                       test2.append(int(test0))
                    except:
                        continue
                case "map<char,int>":
                    flag=True
                case _:
                    test2.append(test0)
        test=tuple(test2)      
        cpptest=pyexpr2cpp(translator,f'{test}',flag) 
        match out_type[0]:
            case 'char':
                flag=True
            case "map<char,int>":
                flag=True
        cpptest=cpptest[1:-1]
        cpptests.append(cpptest)
        if out_type[0]=='vector<string>':
            output = ast.literal_eval(output)
            output2=[]
            if isinstance(output, tuple):
                for out1 in output:
                    if not isinstance(output, str):
                         output2.append(str(out1))
                output=output2
        if out_type[0]=='vector<int>':
            output = ast.literal_eval(output)
            output2=[]
            if isinstance(output, tuple) or isinstance(output, list):
                for out1 in output:
                    if out1!=None:
                        try:
                            output2.append(int(out1))
                        except:
                            pass
                output=output2
        if out_type[0]=='string':
            output=f'"{output.strip('"').strip("'")}"'
        cppout=pyexpr2cpp(translator,str(output),flag)
        match out_type[0]:
            case 'string':
                cppout=f'"{cppout.strip('"').strip("'")}"'
        cppoutputs.append(cppout)
    return cpptests,cppoutputs
    
def cppinputsgens(tests,in_types):
    cpptests=[]

    for i,test in enumerate(tests):
        flag=False
        test=test[0:-1]+',)'
        test2=[]
        try:
            test = ast.literal_eval(test)
        except:
            continue
        for test0,in_type in zip(test,in_types):
            match in_type:
                case "int":
                    try:
                       test2.append(int(test0))
                    except:
                        continue
                case "map<char,int>":
                    flag=True
                case _:
                    test2.append(test0)
        test=tuple(test2)      
        cpptest=pyexpr2cpp(translator,f'{test}',flag) 
        cpptest=cpptest[1:-1]
        cpptests.append(cpptest)
       
    return cpptests


    
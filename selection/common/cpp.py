from utils.project_paths import project_path
from benchmarks.multipl_e.translators.cpp import Translator as Translator0
from benchmarks.multipl_e.translators.cpp_no_type import Translator
from benchmarks.multipl_e.translators.generic import translate_tests
import ast
from tree_sitter_language_pack import get_parser
import os
import io, contextlib

translator=Translator()
def translate_exprcpp(translator, py_expr: ast.AST,flag=False):
    """
    Translates a Python expression to Language L.
    """
    
    match py_expr:
        case ast.Constant(value=s):
            return translator.gen_literal(s,flag)
        case ast.UnaryOp(op=ast.USub(), operand=ast.Constant(value=n)) if type(3) in [int, float]:
            return translator.gen_literal(-n,flag)
        case ast.Name(id):
            if isinstance(id, str):
                if flag:
                    return f"'{id}'",''
                return f'"{id}"',''
            return translator.gen_var(id)
        case ast.List(elts=elts):
            return translator.gen_list([translate_exprcpp(translator, e,flag) for e in elts])
        case ast.Tuple(elts=elts):
            # return translator.gen_tuple([translate_expr(translator, e) for e in elts])
             return translator.gen_list([translate_exprcpp(translator, e,flag) for e in elts])
        case ast.Set(elts=elts):
            return translator.gen_set([translate_exprcpp(translator, e,flag) for e in elts])
        case ast.Dict(keys=keys, values=values):
            return translator.gen_dict(
                [translate_exprcpp(translator, e,flag) for e in keys],
                [translate_exprcpp(translator, e,flag) for e in values],
            )
        case ast.Call(func, args):
            return translator.gen_call(
                translate_exprcpp(translator, func,flag),
                [translate_exprcpp(translator, a,flag) for a in args],
            )
        case _other:
            return translator.gen_literal(py_expr,flag)


def pyexpr2cpp(translator,pystr,flag=False):       
    try:
        asts=ast.parse(pystr,mode='eval').body
    except:
        asts=ast.parse(f"'{pystr}'",mode='eval').body
    try:
        aa=translate_exprcpp(translator,asts,flag)
    except:
        return ''
    return aa[0]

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



def pytest2cpp(py_tests,py_prompt):
    translator=Translator0()
    node = ast.parse(py_prompt)
    promptnode=node.body[0]
    translator.prompt_node=promptnode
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
    return testcode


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
            output=output.split('<str>')[1]
       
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
        try:
            cppout=pyexpr2cpp(translator,str(output),flag)
        except:
            continue
        match out_type[0]:
            case 'string':
                cppout=f'"{cppout.strip('"').strip("'")}"'
        cppoutputs.append(cppout)
    return cpptests,cppoutputs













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

def cpptestsingen0(fnname,ins):

    statment=f'''
#include "{project_path('cppout.h')}"

int main(){{
    printContainerLineByLine({fnname}({ins}));
}}
''' 
    return statment




def cppinputsgens0(tests,in_types):
    cpptests=[]
    flag=False
    for test in tests:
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


# def cppinputsgens0(tests,in_types):
#     cpptests=[]
#     flag=False
#     pyins=[]
#     for tein in tests:
#         flag=False
#         tein=tein[0:-1]+',)'
#         test2=[]
#         try:
#             tein = ast.literal_eval(tein)
#         except:
#             continue
#         for test0,in_type in zip(tein,in_types):
#             match in_type:
#                 case "int":
#                     try:
#                        test2.append(int(test0))
#                     except:
#                         continue
#                 case "map<char,int>":
#                     flag=True
#                 case _:
#                     test2.append(test0)
#         test2=tuple(test2)  
#         cpptest=pyexpr2cpp(translator,f'{test2}',flag) 
#         cpptest=cpptest[1:-1]
#         cpptests.append(cpptest)
#         pyins.append(list(test2))
#     return cpptests,pyins




def genwork(cppcode,cppcase,task_id,codeid,testid,tmp):
    cpp_testcode = f"{cppcode}\n{cppcase}"
    tmp_dir = os.path.join(tmp)
    if not os.path.exists(tmp):
        os.makedirs(tmp_dir,exist_ok=True)
    name=f"test_{task_id}_{codeid}_{testid}.cpp"
    name=os.path.join(tmp_dir,name)
    try:
        open(name, 'w').write(cpp_testcode)
    except:
         open(name, 'w').write('')
    args=(task_id,name,'cpp',tmp_dir,codeid)
    
    return args


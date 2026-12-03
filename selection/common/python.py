import re
from typing import List
from tree_sitter_language_pack import get_parser
import os





def PtestProcess(example_test):
    aa,pyfns=find_deepest_function_calls(example_test)
    return aa,pyfns


def PtestProcess_mbpp(item):
    text=item['pytests'][0]
    
    Ptests=extract_backtick_contents(text)
    if Ptests==[]:
        matches = re.findall(r':(.*?)\n', text, re.DOTALL)  # re.DOTALL 让 . 匹配包括换行符在内的所有字符
        Ptests = [match.strip() for match in matches]
    Ptestss=[]
  
    for pte in Ptests:
        if len(pte)<1000:
            Ptestss.append(extract_arguments_from_ast(pte))  #提取参数
    test_cases = list(set(Ptestss))
    
    pyfns=item['name'].split('_',2)[2]
    return  test_cases,pyfns


def extract_arguments_from_ast(source_code):
    if source_code=='':
        return ''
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

def find_deepest_function_calls(code):
    fnname=''
    parser = get_parser('python')
    # 解析 C++ 代码
    tree = parser.parse(bytes(code, 'utf8'))

    # 获取语法树的根节点
    root_node = tree.root_node

    # 变量存储第一个 assert 语句和所有的函数调用
    assertstatements = []
    results=[]
    # 深度优先遍历函数
    def dfs(node, code, depth):
        # 寻找第一个 assert 语句
        if node.type == 'assert_statement':
                assertstatements.append(node)  # 找到第一个 assert 语句
        for child in node.children:
            dfs(child, code, depth + 1)
    dfs(root_node, code, 0)
    for assertstats in assertstatements:        
        call_expressions = []
        def dfs2(node, code, depth):
            # print(node.type)
            # 如果是 call_expression 类型的节点，记录该节点和深度
            if node==None:
                return
            if node.type == 'call':
                call_expressions.append((depth, node))

            # 遍历子节点
            for child in node.children:
                dfs2(child, code, depth + 1)
        dfs2(assertstats,code, 0)
        if call_expressions==[]:
            continue
        call_expressions.sort(reverse=True, key=lambda x: x[0])
        deepest = call_expressions[0][1]
        # for chind in  deepest.children:
        #     if chind.type=='argument_list':
        results.append(deepest.text.decode())
        for chind in  deepest.children:
 
            if chind.type=='identifier':
                fnname=chind.text.decode()
                break
    return results,fnname




def extract_backtick_contents(text: str) -> List[str]:
    Ptests=re.findall(r"`(.*?)`", text)
    Ptests = [x for x in Ptests if x != ""]
    # Ptests=Ptests.strip("[]").strip("'")
    return Ptests



def PtestProcess0(example_test,text):
    Ptests=extract_backtick_contents(text)
    if Ptests==[]:
        matches = re.findall(r':(.*?)\n', text, re.DOTALL)  # re.DOTALL 让 . 匹配包括换行符在内的所有字符
        Ptests = [match.strip() for match in matches]
    Ptestss=[]
    aa,pyfns=find_deepest_function_calls(example_test)
    Ptests=aa+Ptests
    for pte in Ptests:
        if len(pte)<1000:
            Ptestss.append(extract_arguments_from_ast(pte))  #提取参数
    test_cases = list(set(Ptestss))
    return test_cases,pyfns



def testcode(pyfns,Ptests):
    return f'''
def main():
    for index,code in enumerate({Ptests}):
        try:
            out=eval('{pyfns}'+code)
        except:
            out='Error'
        if isinstance(out, str):
            print(f'{{index}}<str>{{out}}')
        else:
            print(f'{{index}}<+>{{out}}')
main()
'''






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



def pytestcode(pyfns,Ptests):
    smart_print='''
def smart_print(data):
    # 1. 字符串：直接打印 (必须最先判断，防止进入 Iterable)
    if isinstance(data, str):
        print(data)
        return

    # 2. 数字：特殊格式 <n> (排除 bool)
    if isinstance(data, (int, float)) and not isinstance(data, bool):
        if data != data or data == float('inf') or data == float('-inf'):
            pass
        else:
            print(f"<N>{data}")
        return
    if isinstance(data, bool):
        print(str(data).lower())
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
''' 
    return smart_print+f'''
def main():
    for index,code in enumerate({Ptests}):
        try:
            out=eval('{pyfns}'+code)
        except:
            out='failed'
        smart_print(out)
        smart_print(f'\\n')
main()
'''



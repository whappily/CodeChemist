import os
from typing import *
from utils.core_utils import IMPORT_HELPER
from tree_sitter_language_pack import get_parser

from benchmarks.multipl_e.translators.lua import Translator
from benchmarks.multipl_e.translators.generic import translate_tests
import ast
import io, contextlib
from typing import *
from utils.code_utils import process_test,extract_func


translator=Translator()


def extract_lua(source_code):
    parser = get_parser('lua')
    tree = parser.parse(bytes(source_code, 'utf8'))
    out1=''
    out2=''
    # 获取语法树的根节点
    root_node = tree.root_node
    for child in root_node.children:
        if child.type=='function_declaration':
            for child0 in child.children:
                if child0.type=='block':
                    for child0 in child0.children:
                        if child0.type=='variable_declaration':
                            out1=child0.text.decode()
                        if child0.type=='function_call':
                            for child0 in child0.children: 
                                if child0.type=='arguments':
                                    for child0 in child0.children:
                                        if child0.type=='function_call':
                                            out2=child0.text.decode()
    return out1,out2




def compute_scores(data):
    # Step 1: 提取所有值（去掉 \n），并排除 'failed'
    values = []
    for entry in data:
        value = list(entry.values())[0]  # 获取字典的值
        if value != 'failed':
            cleaned_value = value.strip()  # 去掉 \n 和空格
            values.append(cleaned_value)
    
    if not values:  # 如果全是 'failed'，众数不存在
        mode = None
    else:
        # Step 2: 计算众数
        counter = Counter(values)
        mode = counter.most_common(1)[0][0]  # 取出现次数最多的值
    
    # Step 3: 构建分数字典
    score_dict = {}
    for entry in data:
        key = list(entry.keys())[0]
        value = list(entry.values())[0]
        cleaned_value = value.strip()
        
        # 判断得分条件
        if cleaned_value == mode and value != 'failed':
            score_dict[key] = 1
        else:
            score_dict[key] = 0
    
    return score_dict







smartPrint='''
function smartPrint(data)
    if data == nil then
        print("")
        return
    end

    local dataType = type(data)

    if dataType == "string" then
        print(data)
        return
    end
    if dataType == "boolean" then
        print(tostring(data))
        return
    end
    if dataType == "number" then
        if data == data and data ~= math.huge and data ~= -math.huge then
            print(string.format("%.6f", data))
        end
        return
    end
    if dataType == "table" then
        local isArray = true
        local count = 0
        for k, v in pairs(data) do
            count = count + 1
            if type(k) ~= "number" then
                isArray = false
            end
        end
        if isArray and #data ~= count then
            isArray = false
        end

        if isArray then
            for _, item in ipairs(data) do
                smartPrint(item)
            end
        else
            for k, v in pairs(data) do
                smartPrint(k)
                smartPrint(v)
            end
        end
        return
    end
    print(tostring(data))
end
'''


def test_out(javatest):
    out1,ou2=extract_lua(javatest)
    outs=smartPrint+f'''
{out1}
smartPrint({ou2})
'''
    
    return outs





def pytest2lua(py_tests,py_prompt):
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


def genwork(codes,testcode,tmp,task_id,testid,codeid):
    testcode=process_test(codes,testcode,'lua',codeid)
    tmp_dir = os.path.join(tmp, f"{task_id}_{codeid}")
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir,exist_ok=True)
    name=os.path.join(tmp_dir,f'Main_{testid}.lua')
    open(name, 'w').write(testcode)
    args=(task_id,codeid,name,'lua',tmp_dir,f'Main_{testid}',10)
    return args
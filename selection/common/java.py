

from benchmarks.multipl_e.translators.java import Translator
from benchmarks.multipl_e.translators.generic import translate_tests
import ast
import re
import re
import io, contextlib
from typing import *

import os
translator=Translator()

def snake_to_camel(name: str) -> str:
    # 把 _x 变成 X
    return re.sub(r'_([a-zA-Z])', lambda m: m.group(1).upper(), name)




def pytest2java(py_tests,py_prompt):
    translator=Translator()
    node = ast.parse(py_prompt)
    promptnode=node.body[0]
    translator.prompt_node=promptnode
    translator.entry_point=snake_to_camel(promptnode.name)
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
    # if testcode:
    #     javatest=testcode.lstrip(' \n}')+'  '
    #     return javatest
    # else:
    #     return None
    

#    code=code.rsplit('}',2)[0]
            
#             if 'class Solution {' in code:
#                 code=code.rsplit('}',1)[0]
#             try:
#                 code='class Problem'+code.split('class Problem',1)[1]
#             except:
#                 code='class'+code.split('class',1)[1]
#             test_set_up =''





def javagenwork(javacode,javatest,tmp,task_id,codeid,testid):
   
    java_testcode=f"{javacode}\n{javatest}"
    
    tmp_dir = os.path.join(tmp, f"{task_id}_{codeid}")
    if not os.path.exists(tmp_dir):
        os.makedirs(tmp_dir,exist_ok=True)
    name=os.path.join(tmp_dir,f'Main_{testid}.java')
    open(name, 'w').write(java_testcode)
    args=(task_id,codeid,name,'java',tmp_dir,f'Main_{testid}',10)
    return args



   
   
   



def extract_assertions(code):
    # 正则表达式匹配 assert 和 == 或 .equals 之间的内容
    pattern = r"assert\((.*?)\s*(==|\.equals)\s*"
    
    # 使用findall获取所有匹配的内容
    matches = re.findall(pattern, code, re.DOTALL)
    
    # 只提取 assert 和比较符之间的表达式
    result = [match[0].strip() for match in matches]
    
    return result




def javatest_out(javatest):
    javastates=extract_assertions(javatest)
    outs=[]
    for javastate in javastates:
        outs.append(f"smartPrint({javastate});")
    
    
    outs0='''
public static void smartPrint(Object data) {
        if (data == null) {
            System.out.println("");
            return;
        }
        Class<?> clazz = data.getClass();
        if (data instanceof String) {
            System.out.println(data);
            return;
        }
        if (data instanceof Boolean) {
            System.out.println(data.toString().toLowerCase());
            return;
        }
        if (data instanceof Number) {
            double val = ((Number) data).doubleValue();
            if (!Double.isNaN(val) && !Double.isInfinite(val)) {
                System.out.println(String.format("%.6f", val));
            }
            return;
        }

        if (clazz.isArray()) {
            int length = Array.getLength(data);
            for (int i = 0; i < length; i++) {
                smartPrint(Array.get(data, i));
            }
            return;
        }
        if (data instanceof Map) {
            Map<?, ?> map = (Map<?, ?>) data;
            for (Map.Entry<?, ?> entry : map.entrySet()) {
                smartPrint(entry.getKey());
                smartPrint(entry.getValue());
            }
            return;
        }
        if (data instanceof Iterable) {
            for (Object item : (Iterable<?>) data) {
                smartPrint(item);
            }
            return;
        }
        if (data instanceof java.util.Optional) {
            java.util.Optional<?> opt = (java.util.Optional<?>) data;
            // 如果有值，递归调用 smartPrint 打印内部的值；没值打印 null
            smartPrint(opt.orElse(null)); 
            return;
        }
        
        System.out.println(data.toString());
} 
'''+f'''
    public static void main(String[] args) {{
        {'/n'.join(outs)}
    }} 
}}   
'''
    return outs0
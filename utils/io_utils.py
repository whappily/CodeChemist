from .core_utils import import_funs_from_path
import pandas as pd
import glob
import jsonlines
import tqdm
from typing import Any
import json
import pickle
import zlib
import base64
import re
from .core_utils import estimate_pass_at_k,logger
import numpy as np
from collections import Counter

LANGUAGE_NAME = {
   "cpp"        : ".cpp",
   "go"         : ".go",
   "java"       : ".java",
   "JavaScript" : ".js",
   "python"     : ".py",
   "rust"       : ".rust",
   "lua"       : ".lua",
   "OCaml"       : ".ml",
   "Julia"      :    '.jl',
   "r"          : ".R",
}

def write_jsonls(path,array,flag='a'):
    with jsonlines.open(path, flag) as f:
        # w.write(obj)
        for item in array:
            f.write(item)
def write_jsonl(path,obj,flag='a'):
    with jsonlines.open(path, flag) as f:
        f.write(obj)
        
        
def get_most_common_per_column(matrix):
    """
    获取二维数组每一列出现次数最多的字符串和次数
    
    Args:
        matrix: 二维字符串数组
        
    Returns:
        tuple: (出现最多的项的一维数组, 次数数组)
    """
    if not matrix or not matrix[0]:
        return [], []
    
    n_cols = len(matrix[0])
    most_common_items = []
    counts = []
    
    for col in range(n_cols):
        # 提取当前列的所有元素
        column_data = [row[col] for row in matrix if col < len(row)]
        
        if not column_data:
            most_common_items.append(None)
            counts.append(0)
            continue
        # 使用Counter统计频率
        counter = Counter(column_data)
        most_common = counter.most_common(1)[0]  # 获取出现次数最多的项
        
        most_common_items.append(most_common[0])
        counts.append(most_common[1])
    
    return most_common_items, counts

            # if idname not in obj.keys():
            #     obj[idname]=int(obj['question_id'].split('_')[1])

def read_jsonl(file_name,idname='question_id',idrange=None,exceptrange=None):
    with jsonlines.open(file_name, "r") as r:
        for taskid, obj in tqdm.tqdm(enumerate(r)):
            # print(obj)
            if 'name' in obj.keys():
                obj[idname]=int(obj['name'].split('_')[1])
            if exceptrange!=None and obj[idname] in exceptrange:
                continue
            if idrange==None or taskid in range(idrange[0],idrange[1]):
                # outs.append(obj)
                yield obj

def read_jsonl_humanevalx(file_name,idname='question_id',idrange=None,exceptrange=None):
    with jsonlines.open(file_name, "r") as r:
        for taskid, obj in tqdm.tqdm(enumerate(r)):
            try:
                obj[idname]=int(obj[idname].split('/')[1])
            except:
                obj[idname]=int(obj[idname])
            if exceptrange!=None and obj[idname] in exceptrange:
                continue
            if idrange==None or taskid in range(idrange[0],idrange[1]):
                yield obj


def read_jsonl_batch(file_name,batch=36,idrange=None,exceptrange=None):
    objs=[]
    idname='task_id'
    with jsonlines.open(file_name, "r") as r:
        for taskid, obj in tqdm.tqdm(enumerate(r)):
            if idname not in obj.keys():
                obj[idname]=int(obj['name'].split('_')[1])
            else:
                try:
                    obj[idname]=int(obj[idname])
                except:
                    obj[idname]=int(obj[idname].split('/')[1])
            
            if exceptrange!=None and obj[idname] in exceptrange:
                continue
            if idrange==None or taskid in range(idrange[0],idrange[1]):
                objs.append(obj)
                if len(objs)==batch:
                    yield objs
                    objs=[]
        if objs:
            yield objs       
def read_jsonl_batch_live(file_name,batch=36,idrange=None,exceptrange=None,idname='question_id'):
    objs=[]
    idname='task_id'
    with jsonlines.open(file_name, "r") as r:
        for taskid, obj in tqdm.tqdm(enumerate(r)):
            
            if 'question_id' in obj.keys():
                obj['task_id']=int(obj['question_id'].split('_')[1])
            if exceptrange!=None and obj[idname] in exceptrange:
                continue
            if idrange==None or taskid in range(idrange[0],idrange[1]):
                objs.append(obj)
                if len(objs)==batch:
                    yield objs
                    objs=[]
        if objs:
            yield objs

def readparquetbatch_liv(path,batch=36,idrange=None,exceptrange=None):
    idname='question_id'
    parquet_files = glob.glob(path)
    objs=[]
    # parquet_files = glob.glob('datasets/Ag-LiveCodeBench-X/data/*.parquet')
    ids=-1
    for id,file in enumerate(parquet_files):
        # 使用 pandas 读取 .parquet 文件，强制使用 fastparquet 引擎
        df = pd.read_parquet(file, engine='fastparquet')
        for taskid, row in df.iterrows():
            ids+=1
            row=row.to_dict()
            if idname not in row.keys():
                row[idname]=int(row['name'].split('_')[1])
            
            if exceptrange!=None and row[idname] in exceptrange:
                continue
            if idrange==None or ids in range(idrange[0],idrange[1]):
                row['id']=ids
                objs.append(row)
                if len(objs)==batch:
                    yield objs
                    objs=[]
    if objs:
        yield objs
def readparquetbatch(path,batch=36,idrange=None,exceptrange=None):
    idname='task_id'
    parquet_files = glob.glob(path)
    objs=[]
    # parquet_files = glob.glob('datasets/Ag-LiveCodeBench-X/data/*.parquet')
    ids=-1
    for id,file in enumerate(parquet_files):
        # 使用 pandas 读取 .parquet 文件，强制使用 fastparquet 引擎
        df = pd.read_parquet(file, engine='fastparquet')
        for taskid, row in df.iterrows():
            ids+=1
            row=row.to_dict()
            # print(row.keys())
            # assert 0
            if idname not in row.keys():
                row[idname]=int(row['name'].split('_')[1])
            
            if exceptrange!=None and row[idname] in exceptrange:
                continue
            row['id']=ids
            objs.append(row)
            if len(objs)==batch:
                yield objs
                objs=[]
    if objs:
        yield objs
            
def readparquet(path,idname,idrange=None,exceptrange=None):
    parquet_files = glob.glob(path)
    # parquet_files = glob.glob('datasets/Ag-LiveCodeBench-X/data/*.parquet')
    ids=-1
    for id,file in enumerate(parquet_files):
        # 使用 pandas 读取 .parquet 文件，强制使用 fastparquet 引擎
        df = pd.read_parquet(file, engine='fastparquet')
        for taskid, row in df.iterrows():
            ids+=1
            row=row.to_dict()
            if exceptrange!=None and row[idname] in exceptrange:
                continue
            if idrange==None or ids in range(idrange[0],idrange[1]):
                yield row
    

def build_prompt(name):
    myprompt = import_funs_from_path(name,'prompt')
    return myprompt


def getdatasset(path,idname='question_id',id_range=None,exceptrange=None):
    types=path.rsplit('.',1)[1]
    print(types)

    if types=='parquet':
        return readparquet(path,idname,id_range,exceptrange)
    if types=='jsonl':
        return read_jsonl(path,idname,id_range,exceptrange)

def getdatassetbatch(path,batch=36,benchmarks='',id_range=None,exceptrange=None):
    types=path.rsplit('.',1)[1]
    if benchmarks=='livecodex':
        readparq=readparquetbatch_liv
        read_json=readparquetbatch
    else:
        readparq=readparquetbatch
        read_json=read_jsonl_batch

    if types=='parquet':
        return readparq(path,batch,id_range,exceptrange)
    if types=='jsonl':
        return read_json(path,batch,id_range,exceptrange)
    
def decompress_lcb_private_tests(text: str):
    """
    LiveCodeBench compresses its private tests because they are enormous (8GB
    when we write our 499 problem subset to disk).
    """
    test_cases=json.loads(
        pickle.loads(zlib.decompress(base64.b64decode(text.encode("utf-8"))))
    )
    in_strs=[]
    ou_strs=[]
    for test_case in test_cases:
        in_strs.append(test_case['input'])
        ou_strs.append(test_case['output'])
    return {'input':in_strs,'output':ou_strs}
    
def decomopress(text):
    Ptests=[]
    matches = re.findall(r"`([^`]*)`", text, re.S)
    for i, m in enumerate(matches):
        Ptests.append(m)
    
    # matches = re.findall(r'"input":\s*"([^"]+)"}', text)

    for i, m in enumerate(matches, 1):
        Ptests.append(m)
    test_cases = list(set(Ptests))
    return test_cases


def calculatepass(totals,corrects):
    ks=[1,5,10]
    totals = np.array(totals)
    corrects = np.array(corrects)
    pass_at_k = {f"pass@{k}": estimate_pass_at_k(totals, corrects, k).mean()
                    for k in ks if (totals >= k).all()}

    nums=[]
    for num in pass_at_k.values():
        nums.append(round(num*100, 2))
    return nums


def getmyargs(dic0):
    getarg=import_funs_from_path(dic0['argspath'],'getarg')
    argpath=getarg(dic0)
    return argpath





def getnums(results,name,k,target=1.0):
    
    print(name)
    corrects=[]
    totals=[]
    for item in results:
        pythonpass=item[name]
        correct=0
        for it in pythonpass[0:k]:
            if(it)==target:
                correct+=1
        corrects.append(correct)
        totals.append(k)
    totals = np.array(totals)
    corrects = np.array(corrects)
    return totals,corrects



# def calculatepass(results,name,target=1.0):
#     ks=[1,2,3,4,5,6,7,8,9,10]
#     pass_at_k = {}
#     for k in ks:
#         totals,corrects=getnums(results,name,k,target)
#         if (totals >= k).all():
#             pass_at_k[f"pass@{k}"] = estimate_pass_at_k(totals, corrects, k).mean()
#         else:
#             assert 0
#     nums=[]
#     for num in pass_at_k.values():
#         nums.append(round(num*100, 2))
    
#     return nums

def getmyargs(dic0):
    getarg=import_funs_from_path(dic0['argspath'],'getarg')
    argpath=getarg(dic0)
    return argpath

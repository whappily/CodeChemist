from utils.project_paths import output_path
from collections import defaultdict
from utils.io_utils import read_jsonl,write_jsonls,write_jsonl,LANGUAGE_NAME
from collections import Counter
import numpy as np
import sacrebleu
from sklearn.cluster import AgglomerativeClustering
from collections import defaultdict
from tree_sitter_language_pack import  get_parser
import difflib
from functools import partial
import os
from utils.core_utils import logger
from pathlib import Path as path_utils
import shutil

def get_ast_sequence_universal(code, lang_name):
    """
    通用 AST 解析器 (基于 tree-sitter 0.21.3)
    """
    try:
        # 获取 Parser
        # 在 0.21.3 版本中，get_parser 是可以直接工作的，不会报 __init__ 错误
        parser = get_parser(lang_name)
        
        # 解析代码 (需要 bytes 输入)
        tree = parser.parse(bytes(code, "utf8"))
        
        # 遍历提取结构
        sequence = []
        cursor = tree.walk()
        
        visited_children = False
        while True:
            sequence.append(cursor.node.type)
            
            if not visited_children:
                if cursor.goto_first_child():
                    continue
            
            if cursor.goto_next_sibling():
                visited_children = False
                continue
            
            if cursor.goto_parent():
                visited_children = True
                continue
            else:
                break
        return sequence

    except Exception as e:
        print(f"❌ 解析错误 ({lang_name}): {e}")
        return []

def calc_universal_similarity(lang, code_a, code_b):
    seq_a = get_ast_sequence_universal(code_a, lang)
    seq_b = get_ast_sequence_universal(code_b, lang)
    
    if not seq_a or not seq_b: return 0.0
    
    matcher = difflib.SequenceMatcher(None, seq_a, seq_b)
    return matcher.ratio() * 100



def get_most_frequent_results(data_dict):
    # 1. 提取所有的值列表
    all_lists = list(data_dict.values())
    if not all_lists:
        return []
    
    # 2. 获取列表长度（假设所有列表长度一致，例如示例中的 7）
    list_length = len(all_lists[0])
    consensus_result = []

    # 3. 遍历每一个位置 (0 到 list_length-1)
    for i in range(list_length):
        column_values = []

        for lst in all_lists:
            # 确保索引不越界，且排除 'failed' 和空值
            if i < len(lst):
                val = lst[i]
                if  val and val.strip() != 'failed' and 'failed' in val:
                    print(val)
                    assert 0
                if val and 'failed' not in val:
                    column_values.append(val) # 不去掉 \n，保持原样


        if not column_values:
            consensus_result.append('') # 如果该位置全是脏数据，填入空或 'failed\n'
        else:
            counter = Counter(column_values)
            mode = counter.most_common(1)[0][0]
            if 'failed' in mode:
                assert 0
            consensus_result.append(mode)
    return consensus_result


def get_all_clusters(data):
    # 1. 创建反向映射字典: { (元组内容): [key1, key2, ...] }
    content_map = defaultdict(list)

    for key, value_list in data.items():
        # --- 过滤逻辑: 排除全为 failed 的项 ---
        # and len(combined_str) > 0
        combined_str = "".join(value_list)
        if combined_str.replace('failed', '') == '':
            continue
        # --- 核心转换 ---
        # 将 list 转换为 tuple，才能作为字典的 Key
        value_tuple = tuple(value_list)
        # 记录索引
        content_map[value_tuple].append(int(key))
    results = []
    for content_tuple, indices in content_map.items():
        results.append((list(content_tuple), indices))
    
    if not results:
        print(data)
        return [],[]
    # 3. (可选) 按照索引列表的长度降序排序，让最大的聚类排在前面
    results.sort(key=lambda x: len(x[1]), reverse=True)
    all_contents, all_indices = zip(*results)
    return list(all_indices),list(all_contents)


def x2py(pyi,cppi):
    cppi=cppi.replace('failed','').strip().strip('\n')
    pyi=pyi.replace('failed','').strip().strip('\n')
    if '<N>' in pyi:
        pyis=pyi.split('\n')
        cppis=cppi.split('\n')
        if len(pyis)!=len(cppis):
            return False
        else:     
            for index,(pi,ci) in enumerate(zip(pyis,cppis)):
                if '<N>' in pi:
                    pi=pi[3::]
                try:
                    if abs(float(pi)-float(ci))<=1e-4:
                        pyis[index]=ci
                except:
                    continue
        pyi='\n'.join(pyis)

    if pyi==cppi:
        return True
    else:
        return False
    
def cppequalpython(pymax_out,cppresults):
    # print(pymax_out,cppresults)
    if set(cppresults) == {'failed'}:
        return 0
    outs=[]
    if not pymax_out:
        return 0
    for pyi,cppi in zip(pymax_out,cppresults):
        outs.append(x2py(pyi,cppi))
    score=sum(outs)/len(pymax_out)
    return score


def xequalx(pymax_out,cppresults):
    # print(pymax_out,cppresults)
    if set(cppresults) == {'failed'}:
        return 0
    outs=[]
    if not pymax_out:
        return 0
    for pyi,cppi in zip(pymax_out,cppresults):
        if pyi==cppi:
            outs.append(True)
        else:
            outs.append(False)
    score=sum(outs)/len(pymax_out)
    return score



def is_line_equal(py_line, cpp_line, tolerance=1e-4):

    # 去除首尾空白
    py_line = py_line.strip()
    cpp_line = cpp_line.strip()

    if py_line.startswith('<N>'):
        try:
            val_py = float(py_line.replace('<N>', ''))
            val_cpp = float(cpp_line.replace('<N>', ''))
            return abs(val_py - val_cpp) <= tolerance
        except ValueError:
            pass
    return py_line == cpp_line



# def merge_and_renumber_clusters(cpp_clusters, py_clusters):
#     offset=10
#     """
#     将 Python 聚类合并到 C++ 聚类结果中。
#     (交换了参数顺序，以 cpp_clusters 为基准，给 py_clusters 重编码)

#     Args:
#         cpp_clusters: C++ 聚类列表 [(content, indices), ...] (基准，会被修改)
#         py_clusters: Python 聚类列表 [(content, indices), ...] (待合并)
#         offset: Python 索引的起始偏移量 (默认为 10)

#     Returns:
#         合并后的 cpp_clusters 列表
#     """
    
#     # 遍历每一个 Python 聚类 (输入源)
#     for py_content, py_indices in py_clusters:
        
#         # 1. 重编码 Python 索引 (例如 '0' -> '10', '1' -> '11')
#         # 给 py_clusters 的索引加上 offset
#         new_indices = [int(idx) + offset for idx in py_indices]
        
#         is_merged = False
        
#         # 2. 尝试与现有的 C++ 聚类进行匹配
#         for i, (cpp_content, cpp_indices) in enumerate(cpp_clusters):
            
#             # --- 关键注意 ---
#             # 即使外层循环换了，比较函数 cppequalpython 的参数顺序通常建议保持不变：
#             # (py_content, cpp_content)
#             # 因为该函数内部是专门处理第一个参数里的 <N> 标签的。
#             if cppequalpython(py_content, cpp_content)==1.0:
                
#                 # --- 匹配成功：合并索引 ---
#                 # 将重编码后的 Python 索引追加到 C++ 的索引列表中
#                 # print(f"Merge: Py cluster (size {len(new_indices)}) matches Cpp cluster {i}")
#                 cpp_indices.extend(new_indices)
                
#                 # (可选) 重新排序索引，保持整洁
#                 # cpp_indices.sort(key=lambda x: int(x))
                
#                 is_merged = True
#                 break
        
#         # 3. 如果没有匹配到任何现有 C++ 聚类，则追加为新聚类
#         if not is_merged:
#             # print('py',py_content)
#             # print('cpp',cpp_clusters)
#             # assert 0
#             # print(f"No match: Adding new cluster from Py (size {len(new_indices)})")
#             # 将 Python 的内容和重编码后的索引作为新项加入
#             # 注意：这里我们保留 py_content 作为新聚类的内容
#             cpp_clusters.append((py_content, new_indices))
            
#     return cpp_clusters




# def calculate_sharpness(clusters):
#     """
#     基于票差的阶梯尖锐度：
#     - 差距 = 0 (并列第一): 0.0 分 (极高争议/混乱)
#     - 差距 = 1: 0.5 分 (有争议)
#     - 差距 > 1: 1.0 分 (无争议/尖锐)
#     """
#     # 1. 提取各聚类的票数并降序排列
#     vote_counts = sorted([len(indices) for  indices in clusters], reverse=True)
#     # 2. 边界情况：无投票
#     if not vote_counts:
#         return 0.0
        
#     # 3. 边界情况：只有一个聚类（全票通过）
#     if len(vote_counts) == 1:
#         # 只要有票且只有一家，差距视为远大于 1
#         return 1.0 if vote_counts[0] > 0 else 0.0

#     v1 = vote_counts[0]
#     v2 = vote_counts[1]
#     diff = v1 - v2

#     # 4. 根据差距进行阶梯赋值
#     if diff == 0:
#         return 0.0
#     elif diff == 1:
#         return 0.25
#     elif diff == 2:
#         return 0.5
#     elif diff == 3:
#         return 0.75
#     else:  # diff > 2
#         return 1.0



# def find_best_match_index(pythonitem, cppitem):
    
#     indexspy,py_content=get_all_clusters(pythonitem)
#     indexscpps,cpp_contents=get_all_clusters(cppitem)
    
    
#     #  低资源自己投票    
#     if not indexscpps:
#         return 0,0
#     if not indexspy:
#          return indexscpps[0][0],0
#     target_py_content=py_content[0]
#     scores=[]
#     for cpp_content, indexscpp in zip(cpp_contents,indexscpps):
#         score=cppequalpython(target_py_content, cpp_content)
#         scores.append(score)
#     maxscore=max(scores)
#     maxindex=scores.index(maxscore)
#     bestindex=int(indexscpps[maxindex][0])
#     return bestindex,maxscore
    


def find_best_match_index1(target_py_content,cppitem):
    
    # indexm=12
    indexscpps,cpp_contents=get_all_clusters(cppitem)
    if not indexscpps:
        return 0,['']
    scores=[]
    # print(resultscpp)
    for cpp_content in cpp_contents:
        score=cppequalpython(target_py_content, cpp_content)
        scores.append(score)
    maxscore=max(scores)
    maxindex=scores.index(maxscore)
    bestindex=int(indexscpps[maxindex][0])
    return bestindex,scores


def Ours(item,pythonitem):
    # target_py_content=get_most_frequent_results(pythonitem)
    target_py_content=pythonitem['0']
    bestindex,scores=find_best_match_index1(target_py_content,item)
    return bestindex,scores
    # return {'task_id':item['task_id'],f'{language}ours':bestindex,'scores':scores}
    # oudic.append()

def Ours1(item,pythonitem):
    indexspy,py_content=get_all_clusters(pythonitem)
    if py_content:
         bestindex,scores=find_best_match_index1(py_content[0],item)
    else:
        indexspy,py_content=get_all_clusters(item)
        if indexspy:
             bestindex=indexspy[0][0]
        else:
            bestindex=0
        scores=0
    return bestindex,scores



# def bestofn0(modelname='Qwen2_5_1d5B',datasets='multiple'):
#     base=output_path()
#     methods='Ours3'
#     pythondatas=read_jsonl(base+f'/{datasets}/{modelname}/out/python_out.jsonl')
#     pythondic={}
#     for data in pythondatas:
#         pythondic[data['task_id']]=data['results']
    
    
    
#     for language in ['lua','cpp','java']:
#         cppdatas=read_jsonl(base+f'/{datasets}/{modelname}/out/{language}_out.jsonl')
        
 
#         oudics=[]
#         for item in cppdatas:
#             oudic=Ours(item,pythondic)
#             oudics.append(oudic)
#         folder_path=base+f'/{datasets}/{modelname}/{methods}'
#         os.makedirs(folder_path, exist_ok=True)
#         write_jsonls(f'{folder_path}/{language}_{methods}.jsonl',oudic,'w')
                


def cluster_codes_generic(code_list, sim_func=sacrebleu.sentence_bleu, min_similarity=40):
    
    n = len(code_list)
    if n == 0: return []
    if n == 1: return [[0]]
    
    # 1. 计算相似度矩阵
    sim_matrix = np.zeros((n, n))
    
    for i in range(n):
        for j in range(i, n):
            if i == j:
                sim_matrix[i][j] = 100.0
            else:
                score = sim_func(code_list[i], code_list[j])
                sim_matrix[i][j] = score
                sim_matrix[j][i] = score

    # 2. 执行聚类 (距离 = 100 - 相似度)
    dist_matrix = 100 - sim_matrix
    dist_matrix[dist_matrix < 0] = 0
    
    clustering = AgglomerativeClustering(
        n_clusters=None,
        metric='precomputed',
        linkage='average',
        distance_threshold=100 - min_similarity
    )
    labels = clustering.fit_predict(dist_matrix)

    # 3. 整理结果
    temp_groups = defaultdict(list)
    for idx, label in enumerate(labels):
        temp_groups[int(label)].append(idx)
        
    result_list = []
    
    for label, indices in temp_groups.items():
        member_data = []
        
        if len(indices) == 1:
            member_data.append((indices[0], 100.0))
        else:
            for current_idx in indices:
                # 算出该元素与组内其他人的平均分
                other_scores = [sim_matrix[current_idx][other] for other in indices if other != current_idx]
                avg_score = sum(other_scores) / len(other_scores) if other_scores else 0
                member_data.append((current_idx, avg_score))

        # 组内排序：分数高的排前面
        # member_data.sort(key=lambda x: x[1], reverse=True)
        
        sorted_indices = [x[0] for x in member_data]
        sorted_scores = [round(x[1], 2) for x in member_data]
        
        cluster_avg = sum(sorted_scores) / len(sorted_scores)

        # result_list.append({
        #     "cluster_avg": round(cluster_avg, 2),
        #     "indexs": sorted_indices,
        #     "score": sorted_scores
        # })
        result_list.append(sorted_indices)

    # 4. 最终排序 (按聚类大小降序)
    result_list.sort(key=lambda x: (len(x)), reverse=True)
    
    return result_list


def cluster_codes_by_length(code_list, tolerance=20):
    """
    根据代码长度（字符数）进行聚类，并按聚类大小排序。
    
    参数:
        code_list (list): 代码列表
        tolerance (int): 长度容差。
                         表示同一组内的代码长度差异大致在这个范围内。
                         (例如设为 20，则长度 100 和 115 的可能分在一组)
    
    返回:
        list: 包含聚类结果的列表，格式与之前一致。
              score 字段这里代表具体的【代码长度】。
    """
    n = len(code_list)
    if n == 0: return []
    
    # 1. 提取特征：计算每个代码的长度
    # reshape(-1, 1) 是因为 sklearn 需要二维数组 [[len1], [len2], ...]
    lengths = np.array([len(code.strip()) for code in code_list]).reshape(-1, 1)
    
    # 2. 执行聚类
    # metric='euclidean' 表示直接计算数字的差值 (长度差)
    # linkage='complete' 表示组内任意两个成员的差距不能过大 (比较严格)
    if n > 1:
        clustering = AgglomerativeClustering(
            n_clusters=None,
            metric='euclidean',
            linkage='complete', 
            distance_threshold=tolerance
        )
        labels = clustering.fit_predict(lengths)
    else:
        labels = [0]

    # 3. 整理结果
    temp_groups = defaultdict(list)
    for idx, label in enumerate(labels):
        temp_groups[int(label)].append(idx)
        
    result_list = []
    
    for label, indices in temp_groups.items():
        # 获取该组所有代码的长度
        group_lengths = [lengths[i][0] for i in indices]
        
        # 组装数据：(索引, 长度)
        member_data = []
        for i, idx in enumerate(indices):
            member_data.append((idx, group_lengths[i]))
            

        member_data.sort(key=lambda x: x[1], reverse=True)
        
        sorted_indices = [x[0] for x in member_data]
        sorted_scores = [int(x[1]) for x in member_data] # 这里 score 就是长度

        cluster_avg = sum(sorted_scores) / len(sorted_scores)
        
        result_list.append({
            "cluster_avg": round(cluster_avg, 2), # 平均长度
            "indexs": sorted_indices,
            "score": sorted_scores            # 具体的长度
        })
    result_list.sort(key=lambda x: (len(x['indexs']), x['cluster_avg']), reverse=True)
    
    return result_list




def calc_bleu_score(code_a, code_b):
    # 关键点 A: 把 code_b 变成列表 [code_b]
    # 关键点 B: 加上 smooth_method='exp' 防止短代码报错
    # 关键点 C: 最后加上 .score 只取分数数字
    return sacrebleu.sentence_bleu(
        code_a, 
        [code_b], 
        smooth_method='exp'
    ).score


# def clustering_results(modelname,language,datasets='multiple'):
#     base=output_path()
#     methods='Ours1'

#     cppdatas=read_jsonl(base+f'/{datasets}/{modelname}/out/{language}_out.jsonl')
#     cppdic={}
#     for data in cppdatas:
#         cppdic[data['task_id']]=data['results']
#     oudic=[]


#     datas=read_jsonl(base+f'/{datasets}/{modelname}/code/result_{language}.jsonl')
#     resultdics={}
#     for data in datas:
#         indices = [i for i, item in enumerate(data['result']) if item]
#         resultdics[data['task_id']]=indices
    
#     cppcode=read_jsonl(base+f'/{datasets}/{modelname}/code/{language}.jsonl','task_id')
#     oudic=[]
#     oudic1=[]
#     for item in cppcode:
#         # pythonitem=get_most_frequent_results(pythonitem)
#         results_out,_=get_all_clusters(cppdic[item['task_id']])
#         results_blu=cluster_codes_generic(item[f'{language}code'],calc_bleu_score,60)
    
#         results_ast=cluster_codes_generic(item[f'{language}code'],partial(calc_universal_similarity, language),70)
#         results_size_length=cluster_codes_by_length(item[f'{language}code'], tolerance=10)

#         results=resultdics[item['task_id']]
#         lastresult=[]
#         # if calculate_sharpness(results_out)==1.0 and len(results_out[0])>=8:
#             # lastresult.append(True)
#         # if results_blu[0][0] in results:
#         #     lastresult.append(True)
#         # if results_ast[0][0] in results:
#         #     lastresult.append(True)
#         if results_out and results_out[0][0] in results:
#             oudic.append({'task_id':item['task_id'],'results_out':results_out, 'results_blu':results_blu,'results_ast':results_ast,'result':results,'lastresult':True})
#         else:
#             oudic1.append({'task_id':item['task_id'],'results_out':results_out, 'results_blu':results_blu,'results_ast':results_ast,'result':results,'lastresult':False})
        
#         # if results and not lastresult:
#         #     oudic.append({'task_id':item['task_id'],'results_out':results_out, 'results_blu':results_blu,'results_ast':results_ast,'result':results,'lastresult':lasstre})
#         # else:
#         #     oudic1.append({'task_id':item['task_id'],'results_out':results_out, 'results_blu':results_blu,'results_ast':results_ast,'result':results,'lastresult':lastresult})
#     write_jsonls(base+f'/{datasets}/{modelname}/out/{language}_right1.jsonl',oudic,'w')
#     write_jsonls(base+f'/{datasets}/{modelname}/out/{language}_wrong1.jsonl',oudic1,'w')
     





# def bestofn0(modelname,language,datasets,astsim=70):
#     base=output_path()
#     name1=base+f'/{datasets}/{modelname}/{language}_Ours.jsonl'
#     dst=base+f'/{datasets}/{modelname}/select_{language}.jsonl'
#     if os.path.exists(dst):
#         os.rename(base+f'/{datasets}/{modelname}/select_{language}.jsonl',name1)
#         folder_path=base+f'/{datasets}/{modelname}/Ours/'
#         os.makedirs(folder_path, exist_ok=True)
#         shutil.move(name1, folder_path)
#         datas=read_jsonl(folder_path+f'/{language}_Ours.jsonl')
#         oiuts=[]
#         for data in datas:
#             data['task_id']=data['id']
#             del data['id']
#             oiuts.append(data)
#         write_jsonls(folder_path+f'/{language}_Ours.jsonl',oiuts,'w')




def bestofn(modelname,language,datasets,astsim=70,base=None):
    methods='Ours1'
    base=str(base or output_path())
    cppdatas=read_jsonl(base+f'/{datasets}/{modelname}/out/{language}_out.jsonl')
    cppdic={}
    for data in cppdatas:
        try:
            cppdic[data['task_id']]=data['results']
        except:
            print(data['task_id'])
            assert 0
               
    pythondatas=read_jsonl(base+f'/{datasets}/{modelname}/out/python_out.jsonl')
    pythondic={}
    for data in pythondatas:
        pythondic[data['task_id']]=data['results']
        
    resultdics={}
    evaluation_path=base+f'/{datasets}/{modelname}/code/result_{language}.jsonl'
    if os.path.isfile(evaluation_path):
        for data in read_jsonl(evaluation_path,'task_id'):
            flag=1.0 if datasets=='livecodex' else True
            resultdics[data['task_id']]=[i for i,item in enumerate(data['result']) if item==flag]
              
    cppcode=read_jsonl(base+f'/{datasets}/{modelname}/code/{language}.jsonl','task_id')
    oudic=[]
    for item in cppcode:
        if not item['task_id'] in list(cppdic.keys()):
            continue
        results_out=[]
        results_ast=[]
        results=resultdics.get(item['task_id'])
        if not cppdic[item['task_id']] or not isinstance(cppdic[item['task_id']],dict):
            bestindex=0
            source='error'
        else:
            results_out,_=get_all_clusters(cppdic[item['task_id']])
            results_ast=cluster_codes_generic(item[f'{language}code'],partial(calc_universal_similarity, language),astsim)
            
            if len(results_out)==1 and 1<=len(results_ast)<=2:
                bestindex=results_out[0][0]
                source='vote'
            elif item['task_id'] in list(pythondic.keys()):
                bestindex,scores=Ours(cppdic[item['task_id']],pythondic[item['task_id']])
                source='elsehelp'
            else:
                raise ValueError(f"缺少任务 {item['task_id']} 的 Python 执行记录")

        oudic.append({'task_id':item['task_id'],'results_out':results_out,'results_ast':results_ast,'result':results,f'{language}ours':bestindex,'source':source,'lastresult': bestindex in results if results is not None else None})
    folder_path=base+f'/{datasets}/{modelname}/{methods}'
    os.makedirs(folder_path, exist_ok=True)
    write_jsonls(f'{folder_path}/{language}_{methods}.jsonl',oudic,'w')



def bestofn_livecode(modelname,language,datasets,astsim=70,base=None,codebase=None):
    methods='Ours1'
    base=str(base or output_path())
    codebase=path_utils(codebase or path_utils(base)/'livecodex_code')
    
    cppdatas=read_jsonl(base+f'/{datasets}/{modelname}/out/{language}_out.jsonl')
    cppdic={}
    for data in cppdatas:
        try:
            cppdic[data['task_id']]=data['results']
        except:
            print(data['task_id'])
            assert 0
    pythondics=read_jsonl(base+f'/{datasets}/{modelname}/out/python_out.jsonl')
    pythondic={}
    for data in pythondics:
        try:
            pythondic[data['task_id']]=data['results']
        except:
            print(data['task_id'])
            assert 0        
    resultdics={}
    evaluation_path=base+f'/{datasets}/{modelname}/code/result_{language}.jsonl'
    if os.path.isfile(evaluation_path):
        for data in read_jsonl(evaluation_path,'task_id'):
            flag=1.0 if datasets=='livecodex' else True
            resultdics[data['task_id']]=[i for i,item in enumerate(data['result']) if item==flag]
    folder_path=base+f'/{datasets}/{modelname}/{methods}'
    os.makedirs(folder_path, exist_ok=True)
    
    oudics=[]
    for task_id,outputs in cppdic.items():
        codes=[]
        candidate_ids=sorted(int(codeid) for codeid in outputs) if isinstance(outputs,dict) else []
        for codeid in candidate_ids:
            snippet_f=codebase/modelname/language/str(task_id)/f'{codeid}{LANGUAGE_NAME[language]}'
            code=snippet_f.read_text(encoding="utf-8")
            codes.append(code.strip())

        results=resultdics.get(task_id)
        if not task_id in cppdic.keys() or not cppdic[task_id] or not isinstance(cppdic[task_id],dict):
            bestindex=0
            source='error'
            results_out=[]
            results_ast=[]
        else:
            results_out,_=get_all_clusters(cppdic[task_id])
            results_ast=cluster_codes_generic(codes,partial(calc_universal_similarity, language),astsim)
            # AST clustering indexes the code list; map back to actual file IDs.
            results_ast=[[candidate_ids[index] for index in group] for group in results_ast]
            if len(results_out)==1 and len(results_ast)<=2:
                bestindex=results_out[0][0]
                source='vote'
            else:
                bestindex,scores=Ours1(cppdic[task_id],pythondic[task_id])
                source='elsehelp'
        oudic={'task_id':task_id,'results_out':results_out,'results_ast':results_ast,'result':results,f'{language}ours':bestindex,'source':source,'lastresult': bestindex in results if results is not None else None}

        oudics.append(oudic)
    write_jsonls(f'{folder_path}/{language}_{methods}.jsonl',oudics,'w')


def statistics(modelname,language,datasets='multiple'):
    methods='Ours1'
    base=output_path()
    folder_path=base+f'/{datasets}/{modelname}/{methods}'
    
    cppdatas=read_jsonl(f'{folder_path}/{language}_{methods}.jsonl')
    sums=0
    index=0
    for index,data in enumerate(cppdatas):
        if data['source']=='elsehelp':
            sums+=1
    return sums/(index+1)*100
    

# 'Qwen2_5_1d5B','Qwen2_5_7B','Qwen2_5_14B','Qwen2_5_32B',,
# lua','java','cpp
# 'java','cpp',
if __name__ == "__main__":
    from utils.result_analysis import computers
    aaa=[(['multiple','deepseekV3.1','java'],90),(['multiple','4o_mini','lua'],80),(['mbppx','deepseekV3.1','java'],90)]

    # 'Qwen2_5_1d5B',Qwen2_5_7B','Qwen2_5_14B','Qwen2_5_32B','4o_mini','Llama3B'
    # 'Qwen2_5_1d5B','Qwen2_5_7B','Qwen2_5_14B','Qwen2_5_32B','4o_mini','Llama3B',
    # 'Qwen2_5_7B'??'Qwen2_5_32B'??
    for models in ['Qwen2_5_32B']:
        print(f'======{models}=====')
        base=output_path()
        benchmarks='multiple'
        logger.switch_log_file(base+f'/{benchmarks}/{models}'+'/result.log','a')
        for language in ['cpp','lua','java']:
            # if models=='deepseekV3.1' and language=='java':
                # bestofn(models,language,benchmarks,80)
            bestofn(models,language,benchmarks)
            # pa
            # data1=statistics(models,language,benchmarks )
            # logger.info(f'{language}::{data1}')
        computers(models,'Ours+Ours1','lua+java+cpp',benchmarks)

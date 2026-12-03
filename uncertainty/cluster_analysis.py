from utils.project_paths import output_path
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
from pathlib import Path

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


def _selection_inputs(directory, language, dataset):
    def load_outputs(lang):
        path = directory / "out" / f"{lang}_out.jsonl"
        return {item["task_id"]: item["results"] for item in read_jsonl(path)}

    evaluations = {}
    path = directory / "code" / f"result_{language}.jsonl"
    if path.is_file():
        passing = 1.0 if dataset == "livecodex" else True
        for item in read_jsonl(path, "task_id"):
            scores = item["result"] if "result" in item else item[f"{language}pass"]
            evaluations[item["task_id"]] = [i for i, value in enumerate(scores) if value == passing]
    return load_outputs(language), load_outputs("python"), evaluations


def _choose_candidate(task_id, language, codes, outputs, python_outputs, passed, astsim,
                      fallback, candidate_ids=None):
    output_clusters, ast_clusters = [], []
    if not isinstance(outputs, dict) or not outputs:
        best_index, source = 0, "error"
    else:
        output_clusters, _ = get_all_clusters(outputs)
        ast_clusters = cluster_codes_generic(codes, partial(calc_universal_similarity, language), astsim)
        if candidate_ids is not None:
            ast_clusters = [[candidate_ids[index] for index in group] for group in ast_clusters]
        min_clusters = 0 if candidate_ids is not None else 1
        if len(output_clusters) == 1 and min_clusters <= len(ast_clusters) <= 2:
            best_index, source = output_clusters[0][0], "vote"
        else:
            if task_id not in python_outputs:
                raise ValueError(f"Missing Python execution results for task {task_id}")
            best_index, _ = fallback(outputs, python_outputs[task_id])
            source = "elsehelp"
    return {
        "task_id": task_id, "results_out": output_clusters, "results_ast": ast_clusters,
        "result": passed, f"{language}ours": best_index, "source": source,
        "lastresult": best_index in passed if passed is not None else None,
    }


def _write_selection(directory, language, results):
    folder = directory / "Ours1"
    folder.mkdir(parents=True, exist_ok=True)
    write_jsonls(folder / f"{language}_Ours1.jsonl", results, "w")


def bestofn(modelname, language, datasets, astsim=70, base=None):
    directory = Path(base or output_path(), datasets, modelname)
    outputs, python_outputs, evaluations = _selection_inputs(directory, language, datasets)
    results = []
    for item in read_jsonl(directory / "code" / f"{language}.jsonl", "task_id"):
        task_id = item["task_id"]
        if task_id not in outputs:
            continue
        results.append(_choose_candidate(
            task_id, language, item[f"{language}code"], outputs[task_id], python_outputs,
            evaluations.get(task_id), astsim, Ours,
        ))
    _write_selection(directory, language, results)


def bestofn_livecode(modelname, language, datasets, astsim=70, base=None, codebase=None):
    root = Path(base or output_path())
    directory = root / datasets / modelname
    codebase = Path(codebase or root / "livecodex_code") / modelname / language
    outputs, python_outputs, evaluations = _selection_inputs(directory, language, datasets)
    results = []
    for task_id, task_outputs in outputs.items():
        candidate_ids = sorted(map(int, task_outputs)) if isinstance(task_outputs, dict) else []
        candidates = [
            (codebase / str(task_id) / f"{code_id}{LANGUAGE_NAME[language]}").read_text(encoding="utf-8").strip()
            for code_id in candidate_ids
        ]
        results.append(_choose_candidate(
            task_id, language, candidates, task_outputs, python_outputs,
            evaluations.get(task_id), astsim, Ours1, candidate_ids,
        ))
    _write_selection(directory, language, results)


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

from utils.core_utils import EVALUATION
from .livecodebench_runner import *
from .humaneval_runner import *

# 当前包路径
# auto_import()
# args.evalation,save_results,benchmark
# def build_evaluation(cfg,resultpath,codename,language,Greedy=False):
#     myevaluation=EVALUATION.get(cfg.type)
#     myevaluation(cfg,resultpath,codename,language,Greedy)
def build_evaluation(args):
    myevaluation=EVALUATION.build(args)
    return myevaluation
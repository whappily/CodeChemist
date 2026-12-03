import numpy as np
from utils.metrics import estimate_pass_at_k as estimate_pass_at_k


def compute_metrics_from_results(results, k_list=[1, 5]):
    total = []
    correct = []
    task_ids = []
    for task_id, res in results.items():
        all_correct = []
        for generation in res:
            gen = np.array(generation)
            all_correct.append(np.all(gen > 0))
        task_ids.append(task_id)
        total.append(len(all_correct))
        correct.append(sum(all_correct))
    total = np.array(total)
    correct = np.array(correct)
    estimates = {
        f"pass@{k}": estimate_pass_at_k(total, correct, k)
        for k in k_list
        if (total >= k).all()
    }
    pass_at_k = {key: values.mean() for key, values in estimates.items()}
    pass_at_k["detail"] = {
        key: dict(zip(task_ids, values.tolist())) for key, values in estimates.items()
    }
    return pass_at_k


def extract_instance_results(results):
    instance_wise_grades = {}
    for task_id, res in results.items():
        instance_wise_grades[task_id] = []
        for generation in res:
            instance_wise_grades[task_id].append(all([g > 0 for g in generation]))

    instance_wise_grades = [
        v for _, v in sorted(instance_wise_grades.items(), key=lambda item: item[0])
    ]
    return instance_wise_grades

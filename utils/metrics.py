from itertools import repeat
from typing import List, Union

import numpy as np


def estimator(n: int, c: int, k: int) -> float:
    """Compute 1 - comb(n - c, k) / comb(n, k) for one task."""
    if n - c < k:
        return 1.0
    return 1.0 - np.prod(1.0 - k / np.arange(n - c + 1, n + 1))


def estimate_pass_at_k(
    num_samples: Union[int, List[int], np.ndarray],
    num_correct: Union[List[int], np.ndarray],
    k: int,
) -> np.ndarray:
    """Estimate pass@k for each task."""
    if isinstance(num_samples, int):
        samples = repeat(num_samples, len(num_correct))
    else:
        assert len(num_samples) == len(num_correct)
        samples = num_samples
    return np.array([estimator(int(n), int(c), k) for n, c in zip(samples, num_correct)])

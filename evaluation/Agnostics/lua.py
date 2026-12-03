from evaluation.Agnostics.runner import run_snippet, score_cases


def test_snippet(snippet_code, input_str: str, timeout_s: int):
    return run_snippet(["luajit", str(snippet_code)], input_str, timeout_s, errors="ignore")


def testcodefn(question_id, code_id, snippet_code, test_cases, timeout_s=7):
    score = score_cases(
        lambda text, timeout: test_snippet(snippet_code, text, timeout),
        test_cases["input"], test_cases["output"], timeout_s,
    )
    return {"task_id": question_id, "code_id": code_id, "result": score}

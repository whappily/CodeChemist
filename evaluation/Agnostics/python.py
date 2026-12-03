from evaluation.Agnostics.runner import run_snippet, score_cases


def test_snippet(input_str: str, timeout_s: int, snippet_code):
    return run_snippet(["python3", str(snippet_code)], input_str, timeout_s)


def testcodefn(question_id, codeid, snippet_f, test_cases, timeout_s=10):
    snippet_code = snippet_f
    score = score_cases(
        lambda text, timeout: test_snippet(text, timeout, snippet_code),
        test_cases["input"], test_cases["output"], timeout_s,
    )
    return {"id": question_id, "result": score}

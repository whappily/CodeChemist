from evaluation.Agnostics.runner import run_snippet, score_cases


def test_snippet(snippet_code, input_str: str, timeout_s: int):
    return run_snippet(["java", str(snippet_code)], input_str, timeout_s)


def testcodefn(inputs, outputs, question_id, codeid, snippet_code, timeout_s=10):
    score = score_cases(
        lambda text, timeout: test_snippet(snippet_code, text, timeout),
        inputs, outputs, timeout_s, errors=(Exception,),
    )
    return {"question_id": question_id, "code_id": codeid, "result": score}

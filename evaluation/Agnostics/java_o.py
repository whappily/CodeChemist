from evaluation.Agnostics.java import test_snippet
from evaluation.Agnostics.runner import snippet_output


def testcodefn(snippet_code, in_str, timeout_s=10):
    return snippet_output(
        lambda text, timeout: test_snippet(snippet_code, text, timeout),
        in_str, timeout_s, errors=(Exception,),
    ) or ""

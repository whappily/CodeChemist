from evaluation.Agnostics.python import test_snippet as _test_snippet
from evaluation.Agnostics.runner import snippet_output


def test_snippet(input_str: str, snippet_f, timeout_s: int):
    return _test_snippet(input_str, timeout_s, snippet_f)


def testcodefn(snippet_f, in_str, timeout_s=10):
    return snippet_output(
        lambda text, timeout: test_snippet(text, snippet_f, timeout),
        in_str, timeout_s,
    ) or ""

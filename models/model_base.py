import asyncio
import os

import aiohttp


def _required_env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Set the {name} environment variable before using this model.")
    return value


def getmodelapi(name):
    if 'o1_mini' in name:
        api_url = "https://api.bianxie.ai/v1/chat/completions"
        api_key = _required_env("BIANXIE_API_KEY")
        model = "gpt-o1-mini"
    elif 'o4_mini' in name:
        api_url = "https://api.bianxie.ai/v1/chat/completions"
        api_key = _required_env("BIANXIE_API_KEY")
        model = "o4-mini"
    elif '4o-mini' in name:
        api_url = "https://api.a8.hk/v1/chat/completions"
        api_key = _required_env("A8_API_KEY")
        model = "gpt-4o-mini"
    elif 'Qwen' in name:
        api_base = _required_env("QWEN_API_BASE").rstrip("/")
        api_url = f"{api_base}/chat/completions"
        api_key = os.getenv("QWEN_API_KEY")
        model = "openai/default"
    elif 'deepseek' in name:
        api_url = "https://api.deepseek.com/chat/completions"
        api_key = _required_env("DEEPSEEK_API_KEY")
        model = "deepseek-reasoner" if 'deepseekr' in name else "deepseek-chat"
    else:
        raise ValueError(f"Unsupported model: {name}")

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    return api_url, headers, model


def getdspyapi(name):
    import dspy

    if name == 'deepseek':
        return dspy.LM(
            "deepseek/deepseek-chat",
            api_key=_required_env("DEEPSEEK_API_KEY"),
            cache=False,
        )
    if name == '4o-mini':
        return dspy.LM(
            "openai/gpt-4o-mini",
            api_key=_required_env("OPENAI_API_KEY"),
            api_base=os.getenv("OPENAI_API_BASE"),
            cache=False,
        )
    if name == 'qwen':
        return dspy.LM(
            "openai/default",
            api_base=_required_env("QWEN_API_BASE"),
            api_key=os.getenv("QWEN_API_KEY", "unused"),
            model_type="chat",
            max_tokens=4096,
            cache=False,
        )


def make_sampling_params(config):
    return [
        {
            "n": count,
            "temperature": temperature,
            "top_p": config.get("top_p", 0.95),
            "max_tokens": config["max_tokens"],
            "frequency_penalty": config.get("frequency_penalty", 0),
            "presence_penalty": 0,
        }
        for temperature, count in zip(config["temperature"], config["n_samples"])
    ]


async def _request_completions(apiname, prompt, params):
    url, headers, model = getmodelapi(apiname)
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        **params,
    }
    timeout = aiohttp.ClientTimeout(total=600)
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(url, headers=headers, json=data) as response:
            payload = await response.json()

    if "choices" not in payload:
        return None

    results = []
    for choice in payload["choices"]:
        content = choice["message"]["content"]
        if isinstance(content, list):
            raise ValueError("Expected a text completion")
        if content is not None:
            results.append(content)
    usage = payload["usage"]
    return results, [usage["total_tokens"], usage["completion_tokens"]]


async def async_qwen(apiname, prompt, Params, obj=None, language=None, filterfn=None):
    completion = await _request_completions(apiname, prompt, Params)
    if completion is None or obj is None:
        return 0
    results, usage = completion
    if filterfn is not None:
        results = [filterfn(result, obj, language) for result in results]
    if "task_id" in obj:
        task_id = int(obj["task_id"])
    elif "question_id" in obj:
        task_id = obj["question_id"]
    else:
        return 0
    return {"task_id": task_id, "results": results, "usage": usage}


async def async_llm(apiname, prompt, Params, task_id):
    params = Params.copy()
    if "o4_mini" in apiname:
        params.pop("top_p", None)
    completion = await _request_completions(apiname, prompt, params)
    if completion is None:
        return 0
    results, usage = completion
    return {"task_id": task_id, "results": results, "usage": usage}


async def generate_responses(tasks):
    return await asyncio.gather(*tasks)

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


async def async_qwen(apiname,prompt,Params,obj=None,language=None,filterfn=None):
    api_url,headers,modelname=getmodelapi(apiname)
    # if 'o4_mini' in apiname and 'top_p' in Params.keys():
    #     del Params['top_p']
    data = { "model": modelname,
        "messages": [{"role": "user", "content": prompt}],
        # 'response_format':{"type": "json_object"},
        **Params}
    timeout = aiohttp.ClientTimeout(total=600)  
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(api_url, headers=headers, json=data) as response:
            response_json = await response.json()
            results=[]
            if 'choices' not in response_json:
                print(response_json)
                return 0
            total_tokens=response_json['usage']['total_tokens']
            completion_tokens=response_json['usage']['completion_tokens']
            for res in response_json['choices']:
                myres=res['message']['content']
                if not isinstance(myres, list):
                    if myres==None:
                        continue
                    
                    if filterfn==None:
                        results.append(myres)
                    else:
                        results.append(filterfn(myres,obj,language))
                else:
                    assert 0
    if 'task_id' in obj.keys():
        return {'task_id':int(obj['task_id']),'results':results,'usage':[total_tokens,completion_tokens]}
    elif 'question_id' in obj.keys():
        return {'task_id':obj['question_id'],'results':results,'usage':[total_tokens,completion_tokens]}
    else:
        return 0
    
    
async def async_llm(apiname,prompt,Params,task_id):
    api_url,headers,modelname=getmodelapi(apiname)
    if 'o4_mini' in apiname and 'top_p' in Params.keys():
        del Params['top_p']
    data = {
        "model": modelname,
        "messages": [{"role": "user", "content": prompt}],
        **Params,
    }
    
    timeout = aiohttp.ClientTimeout(total=600)  
    async with aiohttp.ClientSession(timeout=timeout) as session:
        async with session.post(api_url, headers=headers, json=data) as response:
            response_json = await response.json()
            results=[]
            if 'choices' not in response_json:
                print(response_json)
                return 0
            total_tokens=response_json['usage']['total_tokens']
            completion_tokens=response_json['usage']['completion_tokens']
            for res in response_json['choices']:
                myres=res['message']['content']
                if not isinstance(myres, list):
                    if myres==None:
                        continue

                    results.append(myres)
                else:
                    assert 0

    return {'task_id':task_id,'results':results,'usage':[total_tokens,completion_tokens]}


async def generate_responses(tasks):
    results = await asyncio.gather(*tasks)
    return results
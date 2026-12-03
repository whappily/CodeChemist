from utils.core_utils import CHAT_FORMAT
import transformers

@CHAT_FORMAT.register_module(name='Deepseek')
@CHAT_FORMAT.register_module(name='Qwen2.5')
def chatformat(input_prompt,tokenizer):
    tokenizer = transformers.AutoTokenizer.from_pretrained(tokenizer, trust_remote_code=True)
    return tokenizer.apply_chat_template([{'role': 'user', 'content': input_prompt}], add_generation_prompt=True,tokenize=False)


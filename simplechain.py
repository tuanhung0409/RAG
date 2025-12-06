from langchain_community.llms import CTransformers
from langchain_core.prompts import PromptTemplate


#cau hinh llm 
modelfile = "models/vinallama-7b-chat_q5_0.gguf"


#load llm
def load_llm(model_path=modelfile):
    llm = CTransformers(model=model_path,
                        model_type="llama",
                        config={'temperature': 0.1,
                                'max_new_tokens': 512,
                                'gpu_layers': 50,
                                'stop': ['<|im_end|>']})  # Dừng khi gặp token kết thúc
    return llm

#tao prompt template
def create_prompt_template(template):
    prompt_template = PromptTemplate(
        input_variables=["context", "question"],
        template=template
    )
    return prompt_template


#tao simple chain (su dung LCEL - LangChain Expression Language)
def create_simple_chain(llm, prompt_template):
    chain = prompt_template | llm
    return chain

#chay thu chain
template = """<|im_start|>system
Bạn là một trợ lí AI hữu ích. Hãy trả lời người dùng một cách chính xác.
<|im_end|>
<|im_start|>user
{question}<|im_end|>
<|im_start|>assistant
"""

prompt = create_prompt_template(template)
llm = load_llm()
chain = create_simple_chain(llm, prompt)

question = "What is the capital of France?"
response = chain.invoke({"context": "", "question": question})

print(response)
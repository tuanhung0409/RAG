from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.llms import Ollama
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough


#câu hình llm với Ollama
def load_llm(model_name="llama3:latest"):
    llm = Ollama(
        model=model_name,
        temperature=0.1,
        num_predict=256,
    )
    return llm

#tạo prompt template
def create_prompt_template(template):
    prompt_template = PromptTemplate(
        input_variables=["context", "question"],
        template=template
    )
    return prompt_template

#format documents
def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

#tao simple chain voi LCEL
def create_qa_chain(llm, prompt_template, vector_db):
    retriever = vector_db.as_retriever(search_type="similarity", search_kwargs={"k": 3})
    
    # LCEL chain
    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | prompt_template
        | llm
        | StrOutputParser()
    )
    return rag_chain

#doc tu vector db
vector_db_path = "vectorstore/faiss_vector_db"
def load_vector_db(vector_db_path=vector_db_path):
    embeddings_model = OllamaEmbeddings(model="nomic-embed-text:latest")
    vector_db = FAISS.load_local(
        vector_db_path,
        embeddings_model,
        allow_dangerous_deserialization=True
    )

    return vector_db


vector_db = load_vector_db()
llm = load_llm()
template = """Sử dụng thông tin sau đây để trả lời câu hỏi. Nếu bạn không biết câu trả lời, hãy nói không biết, đừng cố tạo ra câu trả lời.

Context: {context}

Question: {question}

Answer:"""
prompt = create_prompt_template(template)
chain = create_qa_chain(llm, prompt, vector_db)
#chay thu chain
question = "tôi là ai?"
response = chain.invoke(question)
print(response)
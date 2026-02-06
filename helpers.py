from decouple import config
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient

OPENAI_API_KEY = config("OPENAI_API_KEY")
QDRANT_URL = config("QDRANT_URL")


qdrant_client = QdrantClient(url=QDRANT_URL)

LLM_CONFIG = {
    "model_name": "gpt-5-mini",
    "api_key": OPENAI_API_KEY,
    "request_timeout": 60,
}

EMBEDDINGS_CONFIG = {
    "model": "text-embedding-3-small",  
    "api_key": OPENAI_API_KEY,
}

llm = ChatOpenAI(**LLM_CONFIG)

embeddings = OpenAIEmbeddings(**EMBEDDINGS_CONFIG)

vectorstore = QdrantVectorStore(
    client=qdrant_client, embedding=embeddings, collection_name="wikipedia_articles"
)

retriver = vectorstore.as_retriever(  # as_retriever 方法将向量存储转换为一个检索器对象，允许我们根据查询从向量存储中检索相关的文档。
    search_type="similarity", search_kwargs={"k": 2}
)



message = """
Answer the question using the provided context only. 

{question}

Context:
{context}
"""
prompt_template = ChatPromptTemplate.from_messages([("human", message)])


parser = StrOutputParser()


def get_chain():
    """构建并返回一个处理问答任务的链条（chain）。"""
    return (
        {"context": retriver, "question": RunnablePassthrough()}
        | prompt_template
        | llm
        | parser
    )

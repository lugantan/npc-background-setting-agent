import os
from datetime import datetime
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document

app = FastAPI(title="魔法师助手：叙事中枢")

# --- 1. 初始化模型与数据库 ---
# 注意：确保你的 WSL 能访问 Windows 的 Ollama (localhost 或宿主机 IP)
llm = ChatOpenAI(
    base_url="http://localhost:11434/v1",
    api_key="ollama",
    model="deepseek-r1:14b"
)

embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
INDEX_PATH = "faiss_diary_index"

# 如果索引不存在，先创建一个空的
if not os.path.exists(INDEX_PATH):
    initial_doc = [Document(page_content="世界观：魔王降临，勇者一行的魔法师开始记录日记。", metadata={"importance": 5})]
    db = FAISS.from_documents(initial_doc, embeddings)
    db.save_local(INDEX_PATH)
else:
    db = FAISS.load_local(INDEX_PATH, embeddings, allow_dangerous_deserialization=True)

# --- 2. 数据模型 (DTOs) ---
class DiaryInput(BaseModel):
    content: str
    importance: int = 1
    hero_id: str = "default_hero"

class QuestionRequest(BaseModel):
    question: str
    hero_id: str = "default_hero"

# --- 3. 核心功能：添加日记并检查是否需要压缩 ---
@app.post("/add_log")
async def add_log(entry: DiaryInput):
    # 将新日记存入向量库
    new_doc = Document(
        page_content=entry.content,
        metadata={
            "importance": entry.importance,
            "hero_id": entry.hero_id,
            "timestamp": datetime.now().isoformat()
        }
    )
    db.add_documents([new_doc])
    db.save_local(INDEX_PATH)
    return {"status": "recorded", "msg": "日记已存入向量数据库"}

# --- 4. 核心功能：动态性格与现状问询 ---
@app.post("/ask")
async def ask_assistant(request: QuestionRequest):
    # A. 检索相关背景 (RAG)
    # 我们可以通过 filter 限制只搜该勇者的日记
    docs = db.similarity_search(request.question, k=4)
    context = "\n".join([d.page_content for d in docs])

    # B. 构造 Prompt
    template = """
    你是一位严谨的魔法助手。请根据以下【历史日记】回答主人的问题。
    如果线索中暗示了勇者的性格变化（如变得消极、傲慢或坚毅），请在回答中微妙地体现出来。

    【历史日记】：
    {context}

    【主人提问】：
    {question}

    请用记叙性的语气回答：
    """
    prompt = ChatPromptTemplate.from_template(template)
    chain = prompt | llm

    response = chain.invoke({"context": context, "question": request.question})
    return {"answer": response.content}

# --- 5. 进阶功能：性格画像生成 (每隔一段时间调用一次) ---
@app.post("/analyze_personality/{hero_id}")
async def analyze_personality(hero_id: str):
    # 检索该勇者的所有近期日记
    docs = db.similarity_search(f"勇者 {hero_id} 的所有经历", k=10)
    history = "\n".join([d.page_content for d in docs])

    analysis_template = """
    分析以下勇者的经历，并生成性格画像：
    {history}

    请输出：
    1. 当前性格倾向 (例如：坚定、动摇、鲁莽)
    2. 对魔法师（玩家）的好感度 (0-100)
    3. 潜在风险 (例如：由于多次战败可能叛逃)
    """
    prompt = ChatPromptTemplate.from_template(analysis_template)
    chain = prompt | llm
    
    result = chain.invoke({"history": history})
    return {"personality_report": result.content}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
"""網頁版問答介面，沿用 query.py 的檢索與回答邏輯。

用法：streamlit run app.py
"""
import os

import streamlit as st
from openai import OpenAI

from ingest import load_model, require_env
from query import DEFAULT_LLM_MODEL, answer, retrieve

st.set_page_config(page_title="RAG 問答練習", page_icon="📚")


@st.cache_resource(show_spinner="載入模型與連線中...")
def load_resources():
    """模型與連線只建立一次，之後每次提問重複使用。"""
    from supabase import create_client

    url, key, api_key = require_env("SUPABASE_URL", "SUPABASE_KEY", "OPENROUTER_API_KEY")
    llm = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)
    return create_client(url, key), llm, load_model()


def show_result(item):
    with st.chat_message("user"):
        st.text(item["question"])
    with st.chat_message("assistant"):
        if item["answer"]:
            st.markdown(item["answer"])
        if item["error"]:
            st.error(item["error"])
        for i, m in enumerate(item["matches"], 1):
            label = f"[{i}] {m['source']}（第 {m['chunk_index'] + 1} 塊，相似度 {m['similarity']:.3f}）"
            with st.expander(label):
                st.text(m["content"])


def ask(question):
    item = {"question": question, "answer": "", "error": "", "matches": []}
    try:
        supabase, llm, model = load_resources()
        item["matches"] = retrieve(supabase, model, question)
        if not item["matches"]:
            item["error"] = "資料庫中沒有任何資料，請先執行 python ingest.py"
        else:
            llm_model = os.getenv("OPENROUTER_MODEL") or DEFAULT_LLM_MODEL
            item["answer"] = answer(llm, llm_model, question, item["matches"])
    except SystemExit as error:  # require_env 缺少設定時
        item["error"] = str(error)
    except Exception as error:  # 網路錯誤或免費模型限流
        item["error"] = f"查詢失敗：{error}"
    return item


st.title("📚 RAG 問答練習")
st.caption("只根據資料庫裡的文件回答。每題獨立，不會記得上一題。")

history = st.session_state.setdefault("history", [])
for past in history:
    show_result(past)

question = st.chat_input("輸入問題")
if question and question.strip():
    with st.spinner("查詢中..."):
        result = ask(question.strip())
    history.append(result)
    show_result(result)

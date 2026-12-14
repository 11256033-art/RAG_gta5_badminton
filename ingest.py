"""讀取 ./docs 內的 .txt / .md，切塊、產生向量後寫入 Supabase。

用法：python ingest.py
"""
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "docs"
TABLE_NAME = "documents"
EMBEDDING_MODEL = "BAAI/bge-small-zh-v1.5"  # 512 維
CHUNK_SIZE = 400
CHUNK_OVERLAP = 60
SEPARATORS = ["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]
BATCH_SIZE = 100


def require_env(*names):
    """讀取 .env 並回傳指定的環境變數，缺少時直接結束。"""
    load_dotenv(BASE_DIR / ".env")
    missing = [name for name in names if not os.getenv(name)]
    if missing:
        sys.exit(f"缺少環境變數：{', '.join(missing)}（請參考 .env.example 建立 .env）")
    return [os.environ[name] for name in names]


def split_text(text):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=SEPARATORS,
        keep_separator="end",  # 標點留在句尾，避免下一塊以「。」開頭
    )
    return splitter.split_text(text)


def read_text(path):
    """先試 UTF-8，失敗再試 Big5（cp950，Windows 舊繁中檔案常見）。"""
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        return path.read_text(encoding="cp950")


def load_model():
    # 延後匯入：sentence-transformers 載入較慢
    from sentence_transformers import SentenceTransformer

    print(f"載入 Embedding 模型 {EMBEDDING_MODEL}（第一次會下載模型）...")
    return SentenceTransformer(EMBEDDING_MODEL)


def main():
    url, key = require_env("SUPABASE_URL", "SUPABASE_KEY")

    DOCS_DIR.mkdir(exist_ok=True)
    files = sorted(
        p for p in DOCS_DIR.rglob("*")
        if p.is_file() and p.suffix.lower() in {".txt", ".md"}
    )
    if not files:
        sys.exit(f"{DOCS_DIR} 內沒有 .txt 或 .md 檔案")

    from supabase import create_client

    supabase = create_client(url, key)
    model = load_model()
    total = 0

    for path in files:
        source = path.relative_to(DOCS_DIR).as_posix()
        try:
            chunks = split_text(read_text(path))
        except UnicodeDecodeError:
            print(f"略過 {source}：無法以 UTF-8 或 Big5 解碼")
            continue

        rows = []
        if chunks:
            vectors = model.encode(chunks, normalize_embeddings=True)
            rows = [
                {
                    "source": source,
                    "chunk_index": i,
                    "content": chunk,
                    "embedding": vector.tolist(),
                }
                for i, (chunk, vector) in enumerate(zip(chunks, vectors))
            ]

        # 先刪除同一檔案的舊資料，重複執行才不會產生重複段落
        supabase.table(TABLE_NAME).delete().eq("source", source).execute()
        for start in range(0, len(rows), BATCH_SIZE):
            supabase.table(TABLE_NAME).insert(rows[start:start + BATCH_SIZE]).execute()

        total += len(rows)
        print(f"{source}：寫入 {len(rows)} 塊")

    print(f"完成，共處理 {len(files)} 個檔案、寫入 {total} 塊。")


if __name__ == "__main__":
    main()

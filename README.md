# 零成本 Python RAG 練習

Supabase (pgvector) + 本機 `BAAI/bge-small-zh-v1.5` + OpenRouter `openrouter/free`

## 步驟（PowerShell，在本資料夾內執行）

1. 在 Supabase SQL Editor 執行 `supabase_setup.sql`。
2. 建立虛擬環境並安裝套件：

   ```powershell
   py -m venv .venv
   ```

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

3. 建立設定檔，填入三個值：

   ```powershell
   Copy-Item .env.example .env
   ```

4. 把自己的 `.txt` / `.md` 放進 `docs/`（或執行 `fetch_docs.py` 抓維基百科條目），寫入資料庫：

   ```powershell
   .\.venv\Scripts\python.exe ingest.py
   ```

5. 提問：

   ```powershell
   .\.venv\Scripts\python.exe query.py
   ```

6. 或使用網頁版（只開放本機連線）：

   ```powershell
   .\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
   ```

## 資料來源與授權

`docs/` 內的文章取自中文維基百科，依 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.zh-hant) 授權使用（僅保留純文字）：

- [俠盜獵車手V](https://zh.wikipedia.org/wiki/俠盜獵車手V)
- [羽毛球](https://zh.wikipedia.org/wiki/羽毛球)（`docs/羽球.md`）

## 注意事項

- 切塊：`chunk_size=400`、`chunk_overlap=60`，依段落、換行、句號、逗號的順序切。單句超過 400 字時仍會在逗號處甚至句中切開。
- 重跑 `ingest.py` 會覆蓋同名檔案的資料；從 `docs/` 刪掉的檔案仍留在資料庫，需自行刪除：
  `delete from documents where source = '檔名';`
- 可在 `.env` 加上 `OPENROUTER_MODEL=...` 改用其他模型。免費模型有流量限制。

import os
import requests

os.makedirs("docs", exist_ok=True)

titles = ["俠盜獵車手V", "羽球"]
url = "https://zh.wikipedia.org/w/api.php"
headers = {"User-Agent": "RAGPracticeBot/1.0 (student-project)"}

for title in titles:
    params = {
        "action": "query",
        "format": "json",
        "titles": title,
        "prop": "extracts",
        "explaintext": True,  # 取得乾淨純文字，不含 HTML 標籤
        "variant": "zh-tw",   # 強制轉換為台灣繁體用字
        "redirects": 1,       # 跟隨重新導向（例如「羽球」→「羽毛球」）
    }
    response = requests.get(url, params=params, headers=headers, timeout=30)
    response.raise_for_status()
    pages = response.json()["query"]["pages"]
    page_content = next(iter(pages.values())).get("extract", "")
    if not page_content:
        print(f"略過 {title}：找不到條目內容")
        continue

    filepath = f"docs/{title}.md"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(page_content)
    print(f"已儲存 {filepath}，總字數：{len(page_content)} 字")

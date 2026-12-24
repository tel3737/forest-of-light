import json
import re
from datetime import datetime
from urllib.parse import unquote
import requests
from bs4 import BeautifulSoup

URLS = {
    "七年級": "https://sites.google.com/qpjh.tyc.edu.tw/forest-of-light/%E4%B8%83%E5%B9%B4%E7%B4%9A%E5%B0%8F%E6%A8%B9%E6%9E%97",
    "八年級": "https://sites.google.com/qpjh.tyc.edu.tw/forest-of-light/%E5%85%AB%E5%B9%B4%E7%B4%9A%E5%B0%8F%E6%A8%B9%E6%9E%97",
    "九年級": "https://sites.google.com/qpjh.tyc.edu.tw/forest-of-light/%E4%B9%9D%E5%B9%B4%E7%B4%9A%E5%B0%8F%E6%A8%B9%E6%9E%97",
}

def fetch_grade_scores(grade_name, url):
    prefix = {"七年級": "7", "八年級": "8", "九年級": "9"}[grade_name]
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ForestBot/1.0)"}
    
    results = []
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.encoding = "utf-8"
        soup = BeautifulSoup(resp.text, "html.parser")
        text = soup.get_text(" ", strip=True)

        # 嘗試從頁面文字中匹配「701班 450」或「701: 450」等格式
        for i in range(1, 15):
            cls_code = f"{prefix}{i:02d}"
            pattern = rf"{cls_code}\s*(?:班|:|：|-)?\s*(\d+)"
            match = re.search(pattern, text)
            score = int(match.group(1)) if match else 0
            results.append({"className": cls_code, "score": score})
    except Exception as e:
        print(f"抓取 {grade_name} 失敗: {e}")
        results = [{"className": f"{prefix}{i:02d}", "score": 0} for i in range(1, 15)]
        
    return results

def main():
    output = {
        "updatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "grades": {}
    }
    for grade, url in URLS.items():
        output["grades"][grade] = fetch_grade_scores(grade, url)

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print("data.json 已成功更新！")

if __name__ == "__main__":
    main()

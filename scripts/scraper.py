import csv
import io
import json
import re
from datetime import datetime
import requests

URLS = {
    "七年級": "https://sites.google.com/qpjh.tyc.edu.tw/forest-of-light/%E4%B8%83%E5%B9%B4%E7%B4%9A%E5%B0%8F%E6%A8%B9%E6%9E%97",
    "八年級": "https://sites.google.com/qpjh.tyc.edu.tw/forest-of-light/%E5%85%AB%E5%B9%B4%E7%B4%9A%E5%B0%8F%E6%A8%B9%E6%9E%97",
    "九年級": "https://sites.google.com/qpjh.tyc.edu.tw/forest-of-light/%E4%B9%9D%E5%B9%B4%E7%B4%9A%E5%B0%8F%E6%A8%B9%E6%9E%97",
}

def extract_spreadsheet_id(html_text):
    """從 Google Sites 的內嵌 HTML 原始碼中自動找出 spreadsheetId"""
    # 處理 HTML 實體編碼 (&quot; -> ")
    unescaped = html_text.replace("&quot;", '"')
    match = re.search(r'spreadsheetId\s*:\s*"([a-zA-Z0-9_-]+)"', unescaped)
    return match.group(1) if match else None

def parse_number(val):
    cleaned = re.sub(r"[^0-9.-]", "", str(val or ""))
    return int(float(cleaned)) if cleaned else 0

def fetch_grade_scores(grade_name, site_url):
    prefix = {"七年級": "7", "八年級": "8", "九年級": "9"}[grade_name]
    headers = {"User-Agent": "Mozilla/5.0 (compatible; ForestBot/1.0)"}

    # 建立 14 個班級的預設字典
    class_map = {
        f"{prefix}{i:02d}": {
            "className": f"{prefix}{i:02d}",
            "treeName": f"{prefix}{i:02d}小樹",
            "books": 0,
            "score": 0,
        }
        for i in range(1, 15)
    }

    try:
        # 1. 先抓取 Google Sites 找出試算表 ID
        site_resp = requests.get(site_url, headers=headers, timeout=15)
        site_resp.encoding = "utf-8"
        sheet_id = extract_spreadsheet_id(site_resp.text)

        if not sheet_id:
            print(f"[警告] {grade_name} 找不到 spreadsheetId")
            return list(class_map.values())

        print(f"{grade_name} 找到試算表 ID: {sheet_id}")

        # 2. 直接下載 Google 試算表 CSV
        csv_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/gviz/tq?tqx=out:csv"
        csv_resp = requests.get(csv_url, headers=headers, timeout=15)
        csv_resp.encoding = "utf-8"
        csv_resp.raise_for_status()

        # 3. 解析 CSV 欄位（完全比照學校網頁原本的邏輯）
        reader = csv.reader(io.StringIO(csv_resp.text))
        for cols in reader:
            if len(cols) < 2:
                continue

            class_raw = cols[0].strip()
            match_digits = re.search(r"([789])\s*[-年_班\s]*0?([1-9]|1[0-4])\b", class_raw)
            class_id = ""
            if match_digits:
                class_id = f"{match_digits.group(1)}{int(match_digits.group(2)):02d}"
            elif class_raw.isdigit() and int(class_raw) in range(int(prefix) * 100 + 1, int(prefix) * 100 + 15):
                class_id = class_raw

            if class_id in class_map:
                # B 欄 (index 1)：小樹名稱
                custom_name = cols[1].strip() if len(cols) > 1 else ""
                if custom_name and custom_name not in ("小樹名稱", "樹名"):
                    class_map[class_id]["treeName"] = custom_name

                # C 欄 (index 2)：借閱冊數
                books_val = parse_number(cols[2]) if len(cols) > 2 else 0
                class_map[class_id]["books"] = books_val

                # N 欄 (index 13)：總分（若為 0 則檢查 M 欄 index 12，再為 0 則用 冊數*50）
                pts_val = parse_number(cols[13]) if len(cols) > 13 else 0
                if pts_val == 0 and len(cols) > 12:
                    pts_val = parse_number(cols[12])
                if pts_val == 0 and books_val > 0:
                    pts_val = books_val * 50

                class_map[class_id]["score"] = pts_val

        print(f"{grade_name} 同步完成！")
    except Exception as e:
        print(f"抓取 {grade_name} 失敗: {e}")

    return list(class_map.values())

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

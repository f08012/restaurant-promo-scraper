    urls = data.get('urls', [])# -*- coding: utf-8 -*-
from flask import Flask, request, jsonify, Response
from flask_cors import CORS
import os
import tempfile
from spider import UniversalScraper

# 允許特定來源（根據你的 XAMPP 訪問網址設定）
allowed_origins = [
    "http://localhost:*",        # 允許所有埠
    "http://127.0.0.1:*"         # 明確加入 127.0.0.1
]

app = Flask(__name__)
CORS(app, resources={r"/scrape": {"origins": allowed_origins}})



@app.route('/scrape', methods=['POST'])
def handle_scraping():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "無效的 JSON 格式"}), 400
    
    urls = data.get('urls', [])

    if not urls and 'file' not in request.files:
        return jsonify({"error": "沒有需要處理的 URL"}), 400
    
    # 處理文件上傳
    file_path = None
    if 'file' in request.files:
        uploaded_file = request.files['file']
        _, ext = os.path.splitext(uploaded_file.filename)
        if ext.lower() != '.txt':
            return jsonify({"error": "只支援TXT檔"}), 400
        
        # 保存暫存檔案
        file_path = os.path.join(tempfile.gettempdir(), uploaded_file.filename)
        uploaded_file.save(file_path)
    
    # 執行爬取
    try:
        scraper = UniversalScraper(urls=urls, file_path=file_path)
        results = scraper.execute_scraping()
        scraper.driver.quit()
        
        # 清理暫存檔案
        if file_path and os.path.exists(file_path):
            os.remove(file_path)

                # ▼▼▼ 處理無任何結果情況 ▼▼▼
        output_lines = []
        valid_results = False
        
        for item in results.get("結果", []):
            if "錯誤" in item:
                output_lines.append(f"錯誤: {item['錯誤']}\n")
            else:
                output_lines.append(f"標題:\n{item['標題']}\n\n內容:\n{item['內容']}\n")
                valid_results = True
                
        if not valid_results:
            output_lines.append("※ 本次查詢未找到包含優惠資訊的內容")
            
        return Response("\n".join(output_lines), mimetype="text/plain; charset=utf-8")

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
        

@app.route('/health')
def health_check():
    return jsonify({"status": "healthy"}), 200

if __name__ == "__main__":
    import os  # 若未導入需新增此行
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)



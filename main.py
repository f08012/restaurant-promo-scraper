# -*- coding: utf-8 -*-
import os

from flask import Flask, request, jsonify, Response
from flask_cors import CORS

from spider import UniversalScraper

# 允許本機來源（XAMPP 或 python -m http.server）
allowed_origins = [
    "http://localhost:*",
    "http://127.0.0.1:*"
]

app = Flask(__name__)
CORS(app, resources={r"/scrape": {"origins": allowed_origins}})


@app.route('/scrape', methods=['POST'])
def handle_scraping():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "無效的 JSON 格式"}), 400

    urls = data.get('urls', [])
    if not isinstance(urls, list) or not urls:
        return jsonify({"error": "沒有需要處理的 URL"}), 400

    scraper = None
    try:
        scraper = UniversalScraper(urls=urls)
        results = scraper.execute_scraping()

        output_lines = []
        for item in results.get("結果", []):
            output_lines.append(f"標題:\n{item['標題']}\n\n內容:\n{item['內容']}\n")

        if not output_lines:
            output_lines.append("※ 本次查詢未找到包含優惠資訊的內容")

        return Response("\n".join(output_lines), mimetype="text/plain; charset=utf-8")

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

    finally:
        # 不論成功或失敗都關閉瀏覽器，避免容器內殘留 Chrome 程序
        if scraper:
            scraper.driver.quit()


@app.route('/health')
def health_check():
    return jsonify({"status": "healthy"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

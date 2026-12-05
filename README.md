# restaurant-promo-scraper

競爭對手優惠資訊擷取服務：輸入餐廳網址，後端以 Selenium + BeautifulSoup 擷取頁面內容，並依優惠關鍵字篩選出活動、折扣等資訊，回傳到網頁顯示。

> 本專案是大學專題《餐廳智慧服務管理系統－以北屯地區西餐廳為例》（2025，團隊專題）中，**本人負責的爬蟲模組**。
> 專題其他部分（訂位系統、資料庫、客服機器人、Power BI 分析）由組員負責，不包含在此 Repo。

---

## 專題背景

專題目標是為西餐廳建立一套智慧服務管理系統。其中管理員需要掌握附近競爭對手的資訊（例如促銷活動、會員優惠），因此設計了「輸入競爭對手網址 → 自動擷取並篩選優惠資訊」的功能，減少人工逐一開網頁查看的時間。

## 我負責的範圍

| 項目 | 負責人 |
|---|---|
| 爬蟲程式 `spider.py`（Selenium、BeautifulSoup、內容擷取與關鍵字篩選） | 本人 |
| Flask API `main.py`（`/scrape`、`/health`） | 本人 |
| Docker 容器化與 Google Cloud Run 部署 | 本人 |
| 爬蟲操作頁面 `spi.html` | 本人 |
| 訂位前端、PHP 後端、MySQL 資料庫 | 組員 |
| Chatbase 客服機器人、Power BI 營運分析 | 組員 |

## 系統架構

```mermaid
flowchart LR
    subgraph team["專題其他部分（組員負責，不在此 Repo）"]
        A["顧客 / 管理員網頁<br/>XAMPP：HTML、JS、PHP"] --> B[("MySQL<br/>訂位資料")]
        C["Chatbase 客服機器人"]
        D["Power BI 營運分析"]
    end
    subgraph mine["本 Repo（本人負責）"]
        E["爬蟲操作頁面<br/>spi.html"] -->|"POST /scrape（JSON）"| F["Flask API<br/>Docker + Cloud Run"]
        F --> G["Selenium Headless Chrome<br/>+ BeautifulSoup"]
        G -->|"標題與優惠內容（純文字）"| E
    end
    A -->|"管理員輸入競爭對手網址"| E
    style mine fill:#e8f4ff,stroke:#007bff,stroke-width:2px
```

## 運作流程

![運作流程](docs/flow.png)

1. 管理員在操作頁面輸入網址（逗號分隔），或選擇 TXT 檔（每行一個網址，由瀏覽器讀取後送出）。
2. 前端以 `fetch` 呼叫 Cloud Run 上的 Flask API `/scrape`。
3. 後端建立 `UniversalScraper`，用 Selenium 啟動 Headless Chrome 載入頁面（可處理 JavaScript 動態產生的內容）。
4. BeautifulSoup 解析 HTML：優先取 `<article>` / `<main>`，沒有的話取文字最多的 `<div>` / `<section>`，並移除 `script`、`style`、`nav`、`footer`。
5. 逐行比對優惠關鍵字（例如「優惠」「折」「買一送一」「生日」「會員」），只保留符合的行，並排除含指定排除詞的行。
6. 回傳有找到優惠資訊的網址標題與內容（最多 2000 字）；全部沒找到時顯示「本次查詢未找到包含優惠資訊的內容」。

## 功能

- 一次輸入多個網址，自動去除重複
- 支援 TXT 檔批次匯入網址
- 自動判斷頁面主要內容區塊並清除雜訊
- 依優惠關鍵字逐行篩選，並可設定排除詞降低誤判
- 單一網址失敗不影響其他網址
- URL 記事本：用瀏覽器 localStorage 保存查詢過的網址，可重複送出
- `/health` 健康檢查端點（供 Cloud Run 使用）

## 使用技術

Python 3.9、Flask、flask-cors、Selenium、BeautifulSoup4、Gunicorn、Docker、Google Cloud Run、HTML / CSS / JavaScript

## 專案結構

```
restaurant-promo-scraper/
├── main.py            # Flask API
├── spider.py          # 爬蟲主程式（UniversalScraper）
├── spi.html           # 爬蟲操作頁面
├── requirements.txt
├── Dockerfile         # 安裝 Chrome 與對應版本 ChromeDriver
└── docs/              # README 用圖片
```

## 執行方式

程式中的 Chrome 路徑是 Linux 容器內的路徑，建議用 Docker 執行。

```bash
docker build -t restaurant-promo-scraper .
docker run --rm -p 8080:8080 restaurant-promo-scraper
```

測試 API：

```bash
curl -X POST http://localhost:8080/scrape \
  -H "Content-Type: application/json" \
  -d '{"urls": ["https://example.com"]}'
```

使用操作頁面：把 `spi.html` 裡的 `API_URL` 改成 `http://localhost:8080/scrape`，再用本機伺服器開啟（API 只允許 localhost 來源，直接雙擊開檔會被 CORS 擋下）：

```bash
python -m http.server 8000
# 瀏覽器開啟 http://localhost:8000/spi.html
```

## API

| 方法 | 路徑 | 說明 |
|---|---|---|
| POST | `/scrape` | 內容 `{"urls": ["網址1", "網址2"]}`，回傳純文字結果 |
| GET | `/health` | 回傳 `{"status": "healthy"}` |

## 執行畫面

![執行畫面](docs/screenshot.png)

> 專題展示時的畫面：爬蟲模組已整合進專題的管理平台頁面（平台頁面由組員製作）。

## 開發過程遇到的問題

<!-- 請依實際經驗修改；以下是從程式內容推測的方向，沒有的請刪掉 -->

- **容器內 Chrome 與 ChromeDriver 版本不一致**：Dockerfile 改成先讀取已安裝的 Chrome 版本，再下載對應的 ChromeDriver。
- **Cloud Run 環境沒有圖形介面**：使用 Headless 模式，並加上 `--no-sandbox`、`--disable-dev-shm-usage` 參數。
- **網頁結構各不相同**：沒有針對單一網站寫規則，改用「article / main → 文字最多的區塊」的通用擷取方式。

## 限制

- 使用通用擷取規則，部分網站可能抓到非主要內容。
- 關鍵字比對是單純的文字包含判斷，「送」「值」「節」這類短字容易誤判，也可能漏掉沒用到關鍵字的優惠。
- 爬取失敗的網址和沒找到優惠的網址都不會顯示，畫面上無法分辨兩者。
- 每個網址的內容最多保留 2000 字。
- 網址依序處理，數量多時回應時間會變長。
- 沒有登入驗證，也沒有處理 robots.txt 與請求頻率限制。
- 部署狀態：專題期間部署於 Google Cloud Run，目前已停止服務。<!-- 請依實際狀況修改 -->

## 開發方式與 AI 使用

本模組由本人主導開發，ChatGPT 作為產生程式碼的輔助工具。

**本人負責**
- 設計爬蟲需求：要抓哪些資訊、優惠關鍵字與排除詞的篩選規則
- 逐段理解 AI 產生的程式碼，並在專題報告中講解爬蟲原理
- 測試、除錯，決定修改方向
- Docker 容器化與 Google Cloud Run 部署，並與組員的前端整合

**AI 負責**
- 依照我提供的需求與錯誤訊息產生程式碼

## 聲明

本專案為學習用途。使用時請遵守目標網站的使用條款，不要大量或高頻率爬取。

# -*- coding: utf-8 -*-
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import re

class UniversalScraper:
        def __init__(self, urls=None, file_path=None):
        self.driver = self.setup_driver()
        self.urls = urls if urls else []
        self.file_path = file_path
        # 優惠關鍵字
        self.keywords = [
            '促銷', '折', '優惠', '特價', '活動期間', '半價',
            '限時', '滿額', '贈送', '買一送一', '買1送1', '會員', '節',
            '壽星', '卷', '劵', '生日', '送', '值', '招待', '回饋'
        ]


        
        if self.file_path:
            self._load_urls_from_file()
        
        # 🔧 去除重複的 URL
        self.urls = list(dict.fromkeys(self.urls))

    def setup_driver(self):
        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.add_argument("--remote-debugging-port=9222")
            chrome_options.binary_location = "/usr/bin/google-chrome"
            service = Service(executable_path="/usr/bin/chromedriver")
            return webdriver.Chrome(service=service, options=chrome_options)
        except Exception as e:
            raise RuntimeError(f"瀏覽器啟動失敗: {str(e)}")

    def _contains_keywords(self, text):
        """檢查文本是否包含任何關鍵字"""
        return any(keyword in text for keyword in self.keywords)

    def _should_exclude(self, text):
        """檢查文本是否包含需排除的關鍵字"""
        return any(ex_word in text for ex_word in self.exclude_keywords)

    def _extract_content(self, soup):
        """核心內容提取邏輯（含關鍵字過濾）"""
        main_content = soup.find('article') or soup.find('main')

        if not main_content:
            elements = soup.find_all(['div', 'section'])
            main_content = max(elements, key=lambda x: len(x.text)) if elements else None

        text = "無法提取主要內容"
        if main_content:
            for tag in main_content.find_all(['script', 'style', 'nav', 'footer']):
                tag.decompose()

            raw_text = main_content.get_text(separator='\n', strip=True)

            filtered_lines = []
            for line in raw_text.split('\n'):
                line = line.strip()
                if line and self._contains_keywords(line) and not self._should_exclude(line):
                    filtered_lines.append(line)

            if filtered_lines:
                text = '\n'.join(filtered_lines)
                text = re.sub(r'\n{3,}', '\n\n', text)
                text = text[:2000] + '...' if len(text) > 2000 else text
            else:
                text = "未找到符合條件的優惠資訊"

        return text

    def _load_urls_from_file(self):
        """從文件加載URL"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                self.urls = [line.strip() for line in f if line.strip()]
            print(f"已從文件加載 {len(self.urls)} 個URL")
        except Exception as e:
            raise RuntimeError(f"文件讀取失敗: {str(e)}")

    def scrape_url(self, url):
        """精簡版爬取方法，只返回標題和內容"""
        try:
            self.driver.get(url)
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, 'body'))
            )
            
            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            title = soup.title.string.strip() if soup.title and soup.title.string else "無標題"
            content = self._extract_content(soup)
            
            # 只保留核心字段
            return {
                "標題": title,
                "內容": content
            }
            
        except Exception as e:
            return {
                "錯誤": f"爬取失敗: {str(e)}"
            }

    def execute_scraping(self):
        """執行爬取（過濾無效結果）"""
        if not self.urls:
            return {"錯誤": "沒有需要處理的 URL"}

        results = []
        for url in self.urls:
            result = self.scrape_url(url)
            if "錯誤" not in result and "未找到符合條件的優惠資訊" not in result["內容"]:
                results.append(result)

        return {"結果": results}

if __name__ == "__main__":
    # 使用範例
    scraper = UniversalScraper(urls=[
        "https://www.shaopingzi.com/article_d.php?lang=tw&tb=2&id=498",
        "https://invalid.url"
    ])
    
    # 執行並打印結果（簡化輸出格式）
    results = scraper.execute_scraping().get("結果", [])
    for item in results:
        if "錯誤" in item:
            print(f"錯誤: {item['錯誤']}\n")
        else:
            print(f"標題:\n{item['標題']}\n")
            print(f"內容:\n{item['內容']}\n")

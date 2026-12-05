# -*- coding: utf-8 -*-
import re

from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class UniversalScraper:
    def __init__(self, urls=None):
        self.urls = urls if urls else []

        # 優惠關鍵字：一行文字包含任一關鍵字才保留
        self.keywords = [
            '促銷', '折', '優惠', '特價', '活動期間', '半價',
            '限時', '滿額', '贈送', '買一送一', '買1送1', '會員', '節',
            '壽星', '卷', '劵', '生日', '送', '值', '招待', '回饋'
        ]

        # 排除關鍵字：包含這些字的行不保留（避免誤判）
        self.exclude_keywords = ['高雄夢']

        # 去除重複的 URL（保留原順序）
        self.urls = list(dict.fromkeys(self.urls))

        self.driver = self.setup_driver()

    def setup_driver(self):
        try:
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument("--disable-gpu")
            chrome_options.binary_location = "/usr/bin/google-chrome"
            service = Service(executable_path="/usr/bin/chromedriver")
            return webdriver.Chrome(service=service, options=chrome_options)
        except Exception as e:
            raise RuntimeError(f"瀏覽器啟動失敗: {str(e)}")

    def _contains_keywords(self, text):
        """檢查文本是否包含任何優惠關鍵字"""
        return any(keyword in text for keyword in self.keywords)

    def _should_exclude(self, text):
        """檢查文本是否包含需排除的關鍵字"""
        return any(ex_word in text for ex_word in self.exclude_keywords)

    def _extract_content(self, soup):
        """找出主要內容區塊，只保留含優惠關鍵字的行"""
        main_content = soup.find('article') or soup.find('main')

        if not main_content:
            elements = soup.find_all(['div', 'section'])
            main_content = max(elements, key=lambda x: len(x.text)) if elements else None

        if not main_content:
            return None

        for tag in main_content.find_all(['script', 'style', 'nav', 'footer']):
            tag.decompose()

        raw_text = main_content.get_text(separator='\n', strip=True)

        filtered_lines = []
        for line in raw_text.split('\n'):
            line = line.strip()
            if line and self._contains_keywords(line) and not self._should_exclude(line):
                filtered_lines.append(line)

        if not filtered_lines:
            return None

        text = '\n'.join(filtered_lines)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text[:2000] + '...' if len(text) > 2000 else text

    def scrape_url(self, url):
        """爬取單一網址，回傳標題與優惠內容；失敗或沒有優惠內容回傳 None"""
        try:
            self.driver.get(url)
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, 'body'))
            )

            soup = BeautifulSoup(self.driver.page_source, 'html.parser')
            title = soup.title.string.strip() if soup.title and soup.title.string else "無標題"
            content = self._extract_content(soup)
            if not content:
                return None

            return {"標題": title, "內容": content}

        except Exception as e:
            print(f"爬取失敗 {url}: {e}")
            return None

    def execute_scraping(self):
        """依序爬取所有網址，只回傳找到優惠資訊的結果"""
        results = []
        for url in self.urls:
            result = self.scrape_url(url)
            if result:
                results.append(result)
        return {"結果": results}


if __name__ == "__main__":
    # 使用範例
    scraper = UniversalScraper(urls=["https://example.com"])
    try:
        for item in scraper.execute_scraping()["結果"]:
            print(f"標題:\n{item['標題']}\n")
            print(f"內容:\n{item['內容']}\n")
    finally:
        scraper.driver.quit()

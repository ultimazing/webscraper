from urllib.parse import urlsplit, urljoin
from bs4 import BeautifulSoup, Tag
from typing import TypedDict
import requests
import asyncio
import aiohttp


class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]

class AsyncCrawler():
    def __init__(self, base_url, max_concurrency, max_pages):
        self.base_url = base_url
        self.base_domain = urlsplit(base_url).netloc
        self.page_data = {}
        self.visited = set()
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        self.session = None
        self.max_pages = max_pages
        self.should_stop = False
        self.all_tasks = set()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.session.close()

    async def add_page_visit(self, normalized_url):
        async with self.lock:
            if self.should_stop:
                return False
            if len(self.visited) >= self.max_pages:
                self.should_stop = True
                print("Reached maximum number of pages to crawl.")
                return False        
            if normalized_url in self.visited:
                return False
            else:
                self.visited.add(normalized_url)
                return True
    
    async def get_html(self, url):
        try:
            async with self.session.get(url, headers={"User-Agent": "BootCrawler/1.0"}) as response:
                if response.status >= 400:
                    raise Exception("an error occurred")
                content_type = response.headers.get("content-type")
                if content_type is None or "text/html" not in content_type:
                    raise Exception("content-type is not text/html")
                html = await response.text()
                return html
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None

    async def crawl_page(self, current_url):
        try:
            if self.should_stop:
                return
            if self.base_domain != urlsplit(current_url).netloc:
                return
            normalized_url = normalize_url(current_url)
            if not await self.add_page_visit(normalized_url):
                return
            async with self.semaphore:                
                print(f"Getting an html string from {current_url}")
                html = await self.get_html(current_url)
                if html is None:
                    return
                data = extract_page_data(html, current_url)
                async with self.lock:
                    self.page_data[normalized_url] = data
                next_urls = data["outgoing_links"]
            tasks = []        
            for link in next_urls:
                task = asyncio.create_task(self.crawl_page(link))
                tasks.append(task)
                self.all_tasks.add(task)
            if tasks:
                await asyncio.gather(*tasks)
        finally:
            self.all_tasks.discard(asyncio.current_task())
    
    async def crawl(self):
        await self.crawl_page(self.base_url)
        return self.page_data
    



        

def normalize_url(url: str) -> str:
    url_split = urlsplit(url)
    normalized_url = url_split.netloc + url_split.path
    return normalized_url.rstrip("/")

def get_heading_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find("h1")
    h2 = soup.find("h2")
    if h1 is not None and h1.get_text(strip=True) != "":
        return h1.get_text(strip=True)
    elif h2 is not None and h2.get_text(strip=True) != "":
        return h2.get_text(strip=True)
    else:
        return ""

def get_first_paragraph_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.find("main")
    if main is not None:
        for main_p in main.find_all("p"):
            if main_p.get_text(strip=True) != "":
                return main_p.get_text(strip=True)
    for p in soup.find_all("p"):
        if p.get_text(strip=True) != "":
            return p.get_text(strip=True)
    return ""

def get_urls_from_html(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    links = soup.find_all("a")
    result = []
    for link in links:
        href = link.get('href')
        if href:
            result.append(urljoin(base_url, href))
    return result

def get_images_from_html(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    images = soup.find_all("img")
    result = []
    for image in images:
        src = image.get('src')
        if src:
            result.append(urljoin(base_url, src))
    return result 

def extract_page_data(html: str, page_url: str):
    heading = get_heading_from_html(html)
    first_paragraph = get_first_paragraph_from_html(html)
    outgoing_links = get_urls_from_html(html, page_url)
    image_urls = get_images_from_html(html, page_url)
    return {
        "url" : page_url,
        "heading" : heading,
        "first_paragraph" : first_paragraph,
        "outgoing_links" : outgoing_links,
        "image_urls" : image_urls,
    }

async def crawl_site_async(base_url, max_concurrency, max_pages):
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        data = await crawler.crawl()
        return data










# For testing purposes

if __name__ == "__main__":
#    normalize_url("https://www.boot.dev/blog/path")
#    normalize_url("https://www.boot.dev/blog/path/")
#    normalize_url("http://www.boot.dev/blog/path")
#    normalize_url("http://www.boot.dev/blog/path/")
#    get_heading_from_html("<html><body><h1>Test Title</h1></body></html>")
#    get_heading_from_html("<html><body><h2>Test Two Title</h2></body></html>")
#    get_heading_from_html("<html><body><h1></h1><h2>Backup</h2></html>")
    get_urls_from_html("""
<html>
  <body>
    <h1>Welcome to the Bakery</h1>

    <!-- Absolute link (has the full URL) -->
    <a href="https://other-site.com/reviews">Read our reviews</a>

    <!-- Root-relative link (starts with a slash) -->
    <a href="/menu/pastries">View Pastries</a>

    <!-- Path-relative link (no leading slash) -->
    <a href="about.html">About Us</a>

    <!-- Relative image -->
    <img src="/images/croissant.png" alt="Fresh Croissant" />
  </body>
</html>"
""", "https://bakery.com")
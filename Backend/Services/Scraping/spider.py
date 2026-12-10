"""Scrapy spider for trusted government sites.

Runs as its own process (see scrapedData.py):

    python -m Services.Scraping.spider --sites sites.json --out scraped.jsonl

It starts from each trusted homepage, follows same-site links that look like scheme
pages (yojana, scheme, scholarship, pension, ...) up to --depth, extracts readable text
and writes one JSON line per useful page.
"""
import argparse
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlparse

import lxml.html
import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.http import HtmlResponse

# a page is kept, and a link followed, only if it mentions welfare-scheme vocabulary
SCHEME_HINTS = re.compile(
    r"scheme|yojana|yojna|abhiyan|welfare|kalyan|benefit|beneficiar|scholarship|"
    r"pension|subsidy|loan|insurance|bima|eligib|kisan|mahila|awas|ayushman|"
    r"योजना|छात्रवृत्ति|पेंशन",
    re.IGNORECASE,
)
SKIP_EXTENSIONS = re.compile(
    r"\.(pdf|jpe?g|png|gif|svg|webp|zip|rar|docx?|xlsx?|pptx?|mp4|mp3|avi|apk|exe)(\?|$)",
    re.IGNORECASE,
)
SKIP_PATHS = re.compile(r"login|signin|sign-in|register|logout|captcha|javascript:|mailto:|tel:", re.IGNORECASE)
NOISE_TAGS = "//script|//style|//noscript|//svg|//nav|//footer|//header|//form|//iframe|//*[@role='navigation']"
BLOCK_TAGS = ("p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article", "br", "td", "dd", "dt")
MIN_TEXT_CHARS = 400


def _root_domain(url: str) -> str:
    host = urlparse(url).netloc.lower().split(":")[0]
    return host[4:] if host.startswith("www.") else host


def extract_text(html: str) -> tuple[str, str]:
    """Return (title, readable_text) with navigation/scripts removed."""
    try:
        tree = lxml.html.fromstring(html)
    except (lxml.etree.ParserError, ValueError):
        return "", ""
    title = " ".join(tree.xpath("string(//title)").split())
    for node in tree.xpath(NOISE_TAGS):
        if node.getparent() is not None:
            node.drop_tree()
    main = tree.xpath("//main|//article|//*[@id='content']|//*[@id='main-content']")
    root = main[0] if main else (tree.find("body") if tree.find("body") is not None else tree)
    for node in root.iter(*BLOCK_TAGS):
        node.tail = "\n" + (node.tail or "")
    lines, previous = [], None
    for raw in root.text_content().splitlines():
        line = " ".join(raw.split())
        if len(line) < 3 or line == previous:
            continue
        lines.append(line)
        previous = line
    return title, "\n".join(lines)


class SchemeSpider(scrapy.Spider):
    name = "schemesetu"

    def __init__(self, sites: list[dict], max_pages: int = 15, **kwargs):
        super().__init__(**kwargs)
        self.sites = sites
        self.max_pages = max_pages
        self.scheduled: dict[str, int] = {}
        self.seen: set[str] = set()

    async def start(self):  # Scrapy >= 2.13
        for request in self._initial_requests():
            yield request

    def start_requests(self):  # older Scrapy
        yield from self._initial_requests()

    def _initial_requests(self):
        for site in self.sites:
            url, state = site["url"], site["state"]
            root = _root_domain(url)
            self.scheduled[root] = self.scheduled.get(root, 0) + 1
            self.seen.add(url.rstrip("/"))
            yield scrapy.Request(url, callback=self.parse, meta={"state": state, "root": root}, dont_filter=True)

    def parse(self, response):
        if not isinstance(response, HtmlResponse):
            return
        state, root = response.meta["state"], response.meta["root"]
        title, text = extract_text(response.text)
        if len(text) >= MIN_TEXT_CHARS and SCHEME_HINTS.search(text):
            yield {
                "url": response.url,
                "title": title or response.url,
                "state": state,
                "text": text,
                "scraped_at": datetime.now(timezone.utc).isoformat(),
            }

        for anchor in response.css("a[href]"):
            href = (anchor.attrib.get("href") or "").strip()
            if not href or href.startswith("#") or SKIP_PATHS.search(href) or SKIP_EXTENSIONS.search(href):
                continue
            url = response.urljoin(href).split("#")[0]
            if not url.startswith("http") or not _root_domain(url).endswith(root):
                continue
            anchor_text = " ".join(anchor.css("::text").getall())
            if not (SCHEME_HINTS.search(url) or SCHEME_HINTS.search(anchor_text)):
                continue
            key = url.rstrip("/")
            if key in self.seen or self.scheduled.get(root, 0) >= self.max_pages:
                continue
            self.seen.add(key)
            self.scheduled[root] = self.scheduled.get(root, 0) + 1
            yield response.follow(url, callback=self.parse, meta={"state": state, "root": root})


def run(sites: list[dict], out: str, max_pages: int, depth: int, timeout: int) -> None:
    process = CrawlerProcess(
        settings={
            "BOT_NAME": "schemesetu",
            "USER_AGENT": "SchemeSetuBot/1.0 (public scheme information indexer)",
            "ROBOTSTXT_OBEY": True,
            "CONCURRENT_REQUESTS": 16,
            "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
            "DOWNLOAD_DELAY": 0.5,
            "DOWNLOAD_TIMEOUT": 20,
            "RETRY_TIMES": 1,
            "DEPTH_LIMIT": depth,
            "AUTOTHROTTLE_ENABLED": True,
            "CLOSESPIDER_TIMEOUT": timeout,
            "COOKIES_ENABLED": False,
            "TELNETCONSOLE_ENABLED": False,
            "LOG_LEVEL": "WARNING",
            # each run writes a new timestamped file
            "FEEDS": {out: {"format": "jsonlines", "encoding": "utf8"}},
            "FEED_MODE": "create",  # ignored by older Scrapy versions
        }
    )
    process.crawl(SchemeSpider, sites=sites, max_pages=max_pages)
    process.start()


def main() -> None:
    parser = argparse.ArgumentParser(description="Crawl trusted government sites for scheme pages")
    parser.add_argument("--sites", required=True, help="JSON file: [{url, state}, ...]")
    parser.add_argument("--out", required=True, help="Output JSON-lines file")
    parser.add_argument("--max-pages", type=int, default=15, help="Max pages per site")
    parser.add_argument("--depth", type=int, default=2, help="Link depth to follow")
    parser.add_argument("--timeout", type=int, default=1800, help="Stop crawling after N seconds")
    args = parser.parse_args()
    with open(args.sites, encoding="utf-8") as handle:
        sites = json.load(handle)
    run(sites, args.out, args.max_pages, args.depth, args.timeout)


if __name__ == "__main__":
    main()

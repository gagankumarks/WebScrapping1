"""
scraper.py  –  Multi-site e-commerce scraper
Supports:
  • books.toscrape.com  (always works, no anti-bot)
  • quotes.toscrape.com (demo)
  • Any custom URL via generic fallback extractor
"""

import re
import time
import random
import requests
from typing import Optional
from bs4 import BeautifulSoup


# ─────────────────────────── helpers ────────────────────────────────────────

HEADERS_POOL = [
    {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    },
    {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/123.0.0.0 Safari/537.36"
        ),
        "Accept-Language": "en-GB,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml",
    },
]


def _get(url: str, timeout: int = 15) -> Optional[requests.Response]:
    headers = random.choice(HEADERS_POOL)
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        return resp
    except Exception as exc:
        print(f"[scraper] GET failed for {url}: {exc}")
        return None


def _soup(resp: requests.Response) -> BeautifulSoup:
    return BeautifulSoup(resp.text, "lxml")


def _clean(text: Optional[str]) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


# ─────────────────────────── books.toscrape.com ─────────────────────────────

BOOKS_BASE = "https://books.toscrape.com"
RATING_MAP  = {"One": "1", "Two": "2", "Three": "3", "Four": "4", "Five": "5"}


def _scrape_books_page(url: str) -> list[dict]:
    resp = _get(url)
    if not resp:
        return []
    soup = _soup(resp)
    products = []

    for article in soup.select("article.product_pod"):
        title_tag = article.select_one("h3 a")
        title     = title_tag["title"] if title_tag else _clean(article.get_text())
        price_tag = article.select_one("p.price_color")
        price     = _clean(price_tag.get_text()) if price_tag else "N/A"
        rating_tag = article.select_one("p.star-rating")
        rating    = RATING_MAP.get(rating_tag["class"][1], "N/A") + "/5" if rating_tag else "N/A"
        href      = title_tag["href"] if title_tag else ""
        if href:
            href = href.replace("../", "")
            product_url = f"{BOOKS_BASE}/catalogue/{href}"
        else:
            product_url = ""

        img_tag   = article.select_one("img")
        image_url = ""
        if img_tag:
            src = img_tag.get("src", "")
            src = src.replace("../", "")
            image_url = f"{BOOKS_BASE}/{src}"

        products.append({
            "title":       title,
            "price":       price,
            "rating":      rating,
            "reviews":     "N/A",
            "description": "",
            "category":    "",
            "image_url":   image_url,
            "product_url": product_url,
            "source_site": "books.toscrape.com",
        })

    return products


def _enrich_books_product(product: dict) -> dict:
    """Fetch detail page to get description + category."""
    if not product.get("product_url"):
        return product
    resp = _get(product["product_url"])
    if not resp:
        return product
    soup = _soup(resp)
    desc_tag = soup.select_one("article.product_page > p")
    product["description"] = _clean(desc_tag.get_text()) if desc_tag else ""
    breadcrumbs = soup.select("ul.breadcrumb li")
    if len(breadcrumbs) >= 3:
        product["category"] = _clean(breadcrumbs[-2].get_text())
    return product


def scrape_books(max_pages: int = 3, enrich: bool = True) -> list[dict]:
    """Scrape books.toscrape.com – reliable demo target."""
    all_products: list[dict] = []
    url = f"{BOOKS_BASE}/catalogue/page-1.html"

    for page in range(1, max_pages + 1):
        page_url = f"{BOOKS_BASE}/catalogue/page-{page}.html"
        print(f"[books] Scraping page {page} …")
        products = _scrape_books_page(page_url)
        if not products:
            break
        all_products.extend(products)
        time.sleep(random.uniform(0.4, 0.9))

    if enrich:
        print(f"[books] Enriching {len(all_products)} products …")
        for i, p in enumerate(all_products):
            all_products[i] = _enrich_books_product(p)
            time.sleep(random.uniform(0.2, 0.5))

    return all_products


# ─────────────────────────── generic fallback ───────────────────────────────

def _generic_extract(soup: BeautifulSoup, base_url: str, source: str) -> list[dict]:
    """
    Heuristic extractor: looks for common e-commerce patterns.
    Works as a best-effort fallback for arbitrary sites.
    """
    products = []

    # Try schema.org Product JSON-LD first (most reliable)
    import json
    for script in soup.find_all("script", {"type": "application/ld+json"}):
        try:
            data = json.loads(script.string or "")
            items = data if isinstance(data, list) else [data]
            for item in items:
                if item.get("@type") == "Product":
                    offers = item.get("offers", {})
                    price  = offers.get("price", "N/A") if isinstance(offers, dict) else "N/A"
                    agg    = item.get("aggregateRating", {})
                    products.append({
                        "title":       item.get("name", "Unknown"),
                        "price":       str(price),
                        "rating":      str(agg.get("ratingValue", "N/A")),
                        "reviews":     str(agg.get("reviewCount", "N/A")),
                        "description": _clean(item.get("description", "")),
                        "category":    item.get("category", ""),
                        "image_url":   item.get("image", ""),
                        "product_url": item.get("url", base_url),
                        "source_site": source,
                    })
        except Exception:
            continue

    if products:
        return products

    # Fallback: look for <h1>/<h2> titles + price patterns
    candidates = soup.find_all(["article", "li", "div"],
                                class_=re.compile(r"product|item|card", re.I))
    for el in candidates[:50]:
        title_tag = el.find(["h1", "h2", "h3", "h4", "a"])
        if not title_tag:
            continue
        title = _clean(title_tag.get_text())
        if len(title) < 5:
            continue
        price_text = ""
        for pclass in ["price", "cost", "amount"]:
            pt = el.find(class_=re.compile(pclass, re.I))
            if pt:
                price_text = _clean(pt.get_text())
                break
        img = el.find("img")
        img_url = img["src"] if img and img.get("src") else ""
        link = el.find("a")
        prod_url = ""
        if link and link.get("href"):
            href = link["href"]
            prod_url = href if href.startswith("http") else base_url.rstrip("/") + "/" + href.lstrip("/")

        products.append({
            "title":       title,
            "price":       price_text or "N/A",
            "rating":      "N/A",
            "reviews":     "N/A",
            "description": _clean(el.get_text())[:300],
            "category":    "",
            "image_url":   img_url,
            "product_url": prod_url,
            "source_site": source,
        })

    return products


def scrape_custom_url(url: str) -> list[dict]:
    """Scrape an arbitrary e-commerce URL using heuristics."""
    from urllib.parse import urlparse
    source = urlparse(url).netloc
    resp = _get(url)
    if not resp:
        return []
    soup = _soup(resp)
    return _generic_extract(soup, url, source)


# ─────────────────────────── dispatcher ─────────────────────────────────────

def run_scraper(target: str = "books", pages: int = 3,
                custom_url: str = "") -> list[dict]:
    """
    Main entry:
      target = "books"  → scrape books.toscrape.com
      target = "custom" → scrape custom_url
    """
    if target == "books":
        return scrape_books(max_pages=pages)
    elif target == "custom" and custom_url:
        return scrape_custom_url(custom_url)
    return []

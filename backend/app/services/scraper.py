import re
import time
import random
import logging
from urllib.parse import quote_plus, urljoin

import requests
from bs4 import BeautifulSoup

from app.config import USER_AGENT, REQUEST_TIMEOUT
from app.models.schemas import SearchResult

logger = logging.getLogger(__name__)

AMAZON_BASE = "https://www.amazon.com"

# Persistent session for connection reuse and cookie handling
_session = requests.Session()

HEADERS_LIST = [
    {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
        "Sec-CH-UA": '"Chromium";v="131", "Not_A Brand";v="24"',
        "Sec-CH-UA-Mobile": "?0",
        "Sec-CH-UA-Platform": '"Windows"',
    },
    {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
    },
    {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Safari/605.1.15",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    },
]

# ---------------------------------------------------------------------------
# Fallback mock data — returned when Amazon blocks or scraping fails
# ---------------------------------------------------------------------------
FALLBACK_PRODUCTS = [
    SearchResult(
        title="Apple AirPods Pro (2nd Generation) with USB-C – Noise Cancelling",
        url="https://www.amazon.com/dp/B0D1XD1ZV3",
        image_url="https://m.media-amazon.com/images/I/61SUj2aKoEL._AC_SL1500_.jpg",
        rating=4.7,
        review_count=89421,
        asin="B0D1XD1ZV3",
        price=189.99,
    ),
    SearchResult(
        title="Sony WH-1000XM5 Wireless Noise Canceling Headphones – Black",
        url="https://www.amazon.com/dp/B09XS7JWHH",
        image_url="https://m.media-amazon.com/images/I/51aXvjzcukL._AC_SL1500_.jpg",
        rating=4.6,
        review_count=42315,
        asin="B09XS7JWHH",
        price=278.00,
    ),
    SearchResult(
        title="Samsung Galaxy Buds3 Pro – AI Noise Canceling Wireless Earbuds",
        url="https://www.amazon.com/dp/B0D64Y5TRX",
        image_url="https://m.media-amazon.com/images/I/51d0gmQxYzL._AC_SL1500_.jpg",
        rating=4.3,
        review_count=5823,
        asin="B0D64Y5TRX",
        price=179.99,
    ),
    SearchResult(
        title="Bose QuietComfort Ultra Headphones – Wireless Noise Cancelling",
        url="https://www.amazon.com/dp/B0CCZ1L489",
        image_url="https://m.media-amazon.com/images/I/51VyVfyFbdL._AC_SL1500_.jpg",
        rating=4.4,
        review_count=12874,
        asin="B0CCZ1L489",
        price=349.00,
    ),
    SearchResult(
        title="JBL Tune 760NC Wireless Over-Ear Headphones – Lightweight",
        url="https://www.amazon.com/dp/B09BFHCZK4",
        image_url="https://m.media-amazon.com/images/I/61SUBnMh0jL._AC_SL1500_.jpg",
        rating=4.5,
        review_count=31290,
        asin="B09BFHCZK4",
        price=79.95,
    ),
]


def _get_headers() -> dict:
    return dict(random.choice(HEADERS_LIST))


def _clean_price(price_str: str | None) -> float | None:
    """Extract numeric price from a string like '$29.99' or '$1,299.00'."""
    if not price_str:
        return None
    cleaned = re.sub(r"[^\d.]", "", price_str.replace(",", ""))
    try:
        return round(float(cleaned), 2)
    except (ValueError, TypeError):
        return None


def _clean_rating(rating_str: str | None) -> float | None:
    if not rating_str:
        return None
    match = re.search(r"(\d+\.?\d*)", rating_str)
    return float(match.group(1)) if match else None


def _clean_review_count(review_str: str | None) -> int | None:
    if not review_str:
        return None
    cleaned = re.sub(r"[^\d]", "", review_str.replace(",", ""))
    try:
        return int(cleaned)
    except (ValueError, TypeError):
        return None


def _extract_asin(url: str) -> str | None:
    """Extract ASIN from an Amazon URL."""
    match = re.search(r"/dp/([A-Z0-9]{10})", url)
    if match:
        return match.group(1)
    match = re.search(r"/gp/product/([A-Z0-9]{10})", url)
    return match.group(1) if match else None


def _make_full_url(href: str) -> str:
    if href.startswith("http"):
        return href
    return urljoin(AMAZON_BASE, href)


def _is_blocked(response: requests.Response) -> bool:
    """Check if Amazon blocked the request."""
    text_lower = response.text[:5000].lower()
    blocked_signals = ["robot check", "captcha", "enter the characters you see below",
                       "sorry, we just need to make sure you're not a robot",
                       "automated access to our website"]
    for signal in blocked_signals:
        if signal in text_lower:
            return True
    return False


def _fetch_page(url: str, max_retries: int = 3) -> BeautifulSoup | None:
    """Fetch a page using a persistent session with retries and random delays."""
    for attempt in range(max_retries):
        try:
            if attempt > 0:
                delay = random.uniform(1, 3)
                logger.info(f"Retry {attempt}/{max_retries}, waiting {delay:.1f}s...")
                time.sleep(delay)

            headers = _get_headers()
            response = _session.get(url, headers=headers, timeout=REQUEST_TIMEOUT)

            logger.info(f"[Attempt {attempt+1}] {url} → HTTP {response.status_code} ({len(response.text)} bytes)")

            response.raise_for_status()

            if _is_blocked(response):
                logger.warning(f"Amazon blocked the request (CAPTCHA/robot check). Attempt {attempt+1}/{max_retries}")
                logger.debug(f"Response preview: {response.text[:200]}")
                # Clear cookies and try with fresh headers next time
                _session.cookies.clear()
                continue

            return BeautifulSoup(response.text, "lxml")

        except requests.RequestException as e:
            logger.error(f"Request failed (attempt {attempt+1}/{max_retries}): {e}")

    logger.error(f"All {max_retries} attempts failed for {url}")
    return None


def search_amazon(query: str) -> list[SearchResult]:
    """Search Amazon and return parsed product results."""
    encoded_query = quote_plus(query)
    url = f"{AMAZON_BASE}/s?k={encoded_query}"
    logger.info(f"Searching Amazon: {url}")

    soup = _fetch_page(url)
    if not soup:
        logger.error("Failed to fetch search results page — returning fallback data")
        return []

    results: list[SearchResult] = []

    # Amazon search results are in divs with data-component-type="s-search-result"
    items = soup.select('div[data-component-type="s-search-result"]')

    if not items:
        # Fallback selectors
        items = soup.select("div.s-result-item[data-asin]")

    if not items:
        # Try even broader selector
        items = soup.select('div[data-asin]')

    logger.info(f"Found {len(items)} raw result elements on page")

    if not items:
        logger.warning("No search result elements found in HTML.")
        logger.debug(f"Page title: {soup.title.string if soup.title else 'N/A'}")
        logger.debug(f"HTML preview: {str(soup)[:300]}")

    for item in items:
        try:
            asin = item.get("data-asin", "")
            if not asin or asin == "":
                continue

            # Title — try multiple selectors
            title_el = (
                item.select_one("h2 a span")
                or item.select_one("h2 span")
                or item.select_one("h2")
                or item.select_one('[data-cy="title-recipe"] span')
                or item.select_one("span.a-text-normal")
            )
            title = title_el.get_text(strip=True) if title_el else None
            if not title:
                continue

            # URL
            link_el = item.select_one("h2 a") or item.select_one("a.a-link-normal[href*='/dp/']")
            href = link_el.get("href", "") if link_el else ""
            product_url = _make_full_url(href) if href else f"{AMAZON_BASE}/dp/{asin}"

            # Price — try multiple selectors
            price = None
            price_whole = item.select_one("span.a-price-whole")
            price_frac = item.select_one("span.a-price-fraction")
            if price_whole:
                whole = price_whole.get_text(strip=True).rstrip(".")
                frac = price_frac.get_text(strip=True) if price_frac else "00"
                price = _clean_price(f"{whole}.{frac}")

            if price is None:
                for sel in ["span.a-price span.a-offscreen",
                            "span.a-price:not(.a-text-price) span.a-offscreen",
                            "span.a-color-base"]:
                    price_el = item.select_one(sel)
                    if price_el:
                        price = _clean_price(price_el.get_text(strip=True))
                        if price:
                            break

            # Image
            img_el = item.select_one("img.s-image") or item.select_one("img[data-image-latency='s-product-image']")
            image_url = img_el.get("src", "") if img_el else None

            # Rating
            rating = None
            rating_el = item.select_one("span.a-icon-alt")
            if rating_el:
                rating = _clean_rating(rating_el.get_text(strip=True))
            if rating is None:
                rating_el = item.select_one('i[class*="a-star-"] span')
                if rating_el:
                    rating = _clean_rating(rating_el.get_text(strip=True))

            # Review count — try multiple approaches
            review_count = None
            # Approach 1: aria-label based
            review_el = item.select_one('span[aria-label*="stars"] + span a span')
            if review_el:
                review_count = _clean_review_count(review_el.get_text(strip=True))

            # Approach 2: customerReviews link
            if review_count is None:
                review_el = item.select_one('a[href*="customerReviews"] span')
                if review_el:
                    review_count = _clean_review_count(review_el.get_text(strip=True))

            # Approach 3: look for any link near reviews section
            if review_count is None:
                for rl in item.select("a"):
                    href_val = rl.get("href", "")
                    if "customerReviews" in href_val or "#reviews" in href_val:
                        span = rl.select_one("span")
                        if span:
                            review_count = _clean_review_count(span.get_text(strip=True))
                            break

            results.append(SearchResult(
                title=title,
                url=product_url,
                image_url=image_url,
                rating=rating,
                review_count=review_count,
                asin=asin,
                price=price,
            ))

        except Exception as e:
            logger.warning(f"Error parsing search result item: {e}")
            continue

    logger.info(f"Successfully parsed {len(results)} products for query: '{query}'")
    return results


def scrape_product_page(url: str) -> dict | None:
    """Scrape a single product page for updated price and details."""
    logger.info(f"Scraping product page: {url}")
    soup = _fetch_page(url)
    if not soup:
        logger.error(f"Failed to fetch product page: {url}")
        return None

    try:
        # Title — try multiple selectors
        title = None
        for sel in ["#productTitle", "#title span", "h1#title span"]:
            el = soup.select_one(sel)
            if el:
                title = el.get_text(strip=True)
                if title:
                    break

        # Price — try multiple locations
        price = None
        for selector in [
            "span.priceToPay span.a-offscreen",
            "#corePrice_feature_div span.a-offscreen",
            "span.a-price span.a-offscreen",
            "#priceblock_ourprice",
            "#priceblock_dealprice",
            "#price_inside_buybox",
            'span[data-a-color="price"] span.a-offscreen',
        ]:
            el = soup.select_one(selector)
            if el:
                price = _clean_price(el.get_text(strip=True))
                if price:
                    break

        # Rating
        rating = None
        for sel in ["#acrPopover span.a-icon-alt", 'i[data-hook="average-star-rating"] span',
                     "span.reviewCountTextLinkedHistogram span.a-icon-alt"]:
            el = soup.select_one(sel)
            if el:
                rating = _clean_rating(el.get_text(strip=True))
                if rating:
                    break

        # Review count
        review_count = None
        for sel in ["#acrCustomerReviewText", "#acrCustomerReviewLink span",
                     'span[data-hook="total-review-count"]']:
            el = soup.select_one(sel)
            if el:
                review_count = _clean_review_count(el.get_text(strip=True))
                if review_count:
                    break

        # Image
        img_el = soup.select_one("#landingImage") or soup.select_one("#imgBlkFront") or soup.select_one("#main-image")
        image_url = img_el.get("src") if img_el else None

        asin = _extract_asin(url)

        result = {
            "title": title,
            "url": url,
            "image_url": image_url,
            "rating": rating,
            "review_count": review_count,
            "asin": asin,
            "price": price,
        }
        logger.info(f"Scraped product: title='{title}', price={price}, rating={rating}")
        return result

    except Exception as e:
        logger.error(f"Error scraping product page {url}: {e}")
        return None


def get_fallback_results(query: str) -> list[SearchResult]:
    """Return mock fallback data when Amazon scraping fails."""
    logger.info(f"Returning {len(FALLBACK_PRODUCTS)} fallback products for query: '{query}'")
    return FALLBACK_PRODUCTS

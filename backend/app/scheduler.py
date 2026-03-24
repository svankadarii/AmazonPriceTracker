"""
Local scheduler for periodic re-scraping of tracked products.

Run standalone:  python -m app.scheduler
"""
import logging
import time
from apscheduler.schedulers.blocking import BlockingScheduler

from app.config import SCRAPE_INTERVAL_HOURS
from app.db.database import init_db
from app.db.repository import get_all_tracked_product_urls, upsert_product
from app.services.scraper import scrape_product_page
from app.models.schemas import ProductCreate

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def rescrape_all_products():
    """Re-scrape all tracked products to update prices."""
    products = get_all_tracked_product_urls()
    logger.info(f"Starting scheduled re-scrape of {len(products)} products...")

    for i, product in enumerate(products):
        try:
            scraped = scrape_product_page(product["url"])
            if scraped and scraped.get("price") is not None:
                updated = ProductCreate(
                    title=scraped.get("title", "Unknown"),
                    url=product["url"],
                    image_url=scraped.get("image_url"),
                    rating=scraped.get("rating"),
                    review_count=scraped.get("review_count"),
                    asin=product.get("asin") or scraped.get("asin"),
                    price=scraped["price"],
                )
                upsert_product(updated)
                logger.info(f"[{i+1}/{len(products)}] Updated: {scraped.get('title', product['url'])} — ${scraped['price']}")
            else:
                logger.warning(f"[{i+1}/{len(products)}] Failed to scrape: {product['url']}")

            # Random delay between requests to be respectful
            time.sleep(2 + (i % 3))

        except Exception as e:
            logger.error(f"Error re-scraping product {product['id']}: {e}")

    logger.info("Scheduled re-scrape complete.")


def main():
    init_db()
    scheduler = BlockingScheduler()
    scheduler.add_job(
        rescrape_all_products,
        "interval",
        hours=SCRAPE_INTERVAL_HOURS,
        id="rescrape_all",
        name=f"Re-scrape all products every {SCRAPE_INTERVAL_HOURS} hours",
    )
    logger.info(f"Scheduler started. Re-scraping every {SCRAPE_INTERVAL_HOURS} hours.")
    logger.info("Press Ctrl+C to stop.")

    # Run once immediately on startup
    rescrape_all_products()

    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("Scheduler stopped.")


if __name__ == "__main__":
    main()

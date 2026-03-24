import csv
import io
import logging
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.services.scraper import search_amazon, scrape_product_page, get_fallback_results
from app.models.schemas import (
    ProductCreate, ProductResponse, ProductDetailResponse,
    ScrapeProductRequest, PriceHistoryEntry,
)
from app.db.repository import (
    upsert_product, get_all_products, get_product_by_id,
    get_price_history, toggle_favorite, export_price_history_csv,
)

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/search")
def search(q: str = Query(..., min_length=1, description="Search query")):
    """Search Amazon for products matching the query."""
    results = search_amazon(q)

    if not results:
        logger.warning(f"Live scraping returned 0 results for '{q}' — using fallback data")
        fallback = get_fallback_results(q)
        return {
            "results": [r.model_dump() for r in fallback],
            "count": len(fallback),
            "message": "Amazon may be blocking requests. Showing sample data so the UI remains usable.",
            "is_fallback": True,
        }

    return {"results": [r.model_dump() for r in results], "count": len(results), "is_fallback": False}


@router.post("/scrape")
def scrape_and_save(req: ScrapeProductRequest):
    """Save a product from search results (or re-scrape an existing one)."""
    product = ProductCreate(
        title=req.title or "Unknown",
        url=req.url,
        image_url=req.image_url,
        rating=req.rating,
        review_count=req.review_count,
        asin=req.asin,
        price=req.price,
    )
    product_id = upsert_product(product)
    saved = get_product_by_id(product_id)
    return {"message": "Product saved", "product": saved}


class ScrapeUrlRequest(BaseModel):
    url: str


@router.post("/scrape-url")
def scrape_url(req: ScrapeUrlRequest):
    """Scrape a single Amazon product by URL and save it."""
    if "amazon.com" not in req.url and "amzn." not in req.url:
        raise HTTPException(status_code=400, detail="URL must be an Amazon product link")

    scraped = scrape_product_page(req.url)
    if not scraped:
        raise HTTPException(status_code=502, detail="Failed to scrape product page. Amazon may be blocking the request.")

    product = ProductCreate(
        title=scraped.get("title") or "Unknown Product",
        url=req.url,
        image_url=scraped.get("image_url"),
        rating=scraped.get("rating"),
        review_count=scraped.get("review_count"),
        asin=scraped.get("asin"),
        price=scraped.get("price"),
    )
    product_id = upsert_product(product)
    saved = get_product_by_id(product_id)
    return {"message": "Product scraped and saved", "product": saved}


@router.post("/products/{product_id}/rescrape")
def rescrape_product(product_id: int):
    """Re-scrape a single product to get updated price."""
    product = get_product_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    scraped = scrape_product_page(product["url"])
    if not scraped:
        raise HTTPException(status_code=502, detail="Failed to scrape product page")

    updated = ProductCreate(
        title=scraped.get("title") or product["title"],
        url=product["url"],
        image_url=scraped.get("image_url") or product["image_url"],
        rating=scraped.get("rating") or product["rating"],
        review_count=scraped.get("review_count") or product["review_count"],
        asin=scraped.get("asin") or product["asin"],
        price=scraped.get("price"),
    )
    upsert_product(updated)
    refreshed = get_product_by_id(product_id)
    return {"message": "Product re-scraped", "product": refreshed}


@router.get("/products", response_model=list[ProductResponse])
def list_products(
    sort_by: str = Query("updated_at", description="Sort field"),
    order: str = Query("desc", description="asc or desc"),
    favorites_only: bool = Query(False, description="Show only favorites"),
):
    """List all tracked products."""
    products = get_all_products(sort_by=sort_by, order=order, favorites_only=favorites_only)
    return products


@router.get("/products/{product_id}")
def get_product(product_id: int):
    """Get a single product with its price history."""
    product = get_product_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    history = get_price_history(product_id)
    return {**product, "price_history": history}


@router.get("/products/{product_id}/history")
def get_product_history(product_id: int):
    """Get price history for a product."""
    product = get_product_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    history = get_price_history(product_id)
    return {"product_id": product_id, "history": history}


@router.post("/products/{product_id}/favorite")
def favorite_product(product_id: int):
    """Toggle favorite status for a product."""
    product = get_product_by_id(product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    is_fav = toggle_favorite(product_id)
    return {"product_id": product_id, "is_favorite": is_fav}


@router.get("/products/{product_id}/export")
def export_csv(product_id: int):
    """Export price history as CSV."""
    rows = export_price_history_csv(product_id)
    if not rows:
        raise HTTPException(status_code=404, detail="No data found")

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["title", "url", "price", "scraped_at"])
    writer.writeheader()
    writer.writerows(rows)
    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=price_history_{product_id}.csv"},
    )

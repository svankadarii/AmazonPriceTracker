from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ProductBase(BaseModel):
    title: str
    url: str
    image_url: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    asin: Optional[str] = None


class ProductCreate(ProductBase):
    price: Optional[float] = None


class PriceHistoryEntry(BaseModel):
    id: int
    product_id: int
    price: float
    scraped_at: str


class ProductResponse(BaseModel):
    id: int
    title: str
    url: str
    image_url: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    asin: Optional[str] = None
    is_favorite: bool = False
    current_price: Optional[float] = None
    created_at: str
    updated_at: str


class ProductDetailResponse(ProductResponse):
    price_history: list[PriceHistoryEntry] = []


class ScrapeRequest(BaseModel):
    query: str


class ScrapeProductRequest(BaseModel):
    url: str
    title: Optional[str] = None
    image_url: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    asin: Optional[str] = None
    price: Optional[float] = None


class SearchResult(BaseModel):
    title: str
    url: str
    image_url: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    asin: Optional[str] = None
    price: Optional[float] = None

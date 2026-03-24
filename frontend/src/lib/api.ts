import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";

const api = axios.create({
  baseURL: API_URL,
  timeout: 30000,
});

export interface SearchResult {
  title: string;
  url: string;
  image_url: string | null;
  rating: number | null;
  review_count: number | null;
  asin: string | null;
  price: number | null;
}

export interface Product {
  id: number;
  title: string;
  url: string;
  image_url: string | null;
  rating: number | null;
  review_count: number | null;
  asin: string | null;
  is_favorite: boolean;
  current_price: number | null;
  created_at: string;
  updated_at: string;
}

export interface PriceHistory {
  id: number;
  product_id: number;
  price: number;
  scraped_at: string;
}

export interface ProductDetail extends Product {
  price_history: PriceHistory[];
}

export interface SearchResponse {
  results: SearchResult[];
  count?: number;
  message?: string;
  is_fallback?: boolean;
}

export async function searchProducts(query: string) {
  const { data } = await api.get<SearchResponse>("/search", {
    params: { q: query },
  });
  return data;
}

export async function scrapeByUrl(url: string) {
  const { data } = await api.post("/scrape-url", { url });
  return data;
}

export async function saveProduct(product: SearchResult) {
  const { data } = await api.post("/scrape", product);
  return data;
}

export async function getProducts(
  sortBy = "updated_at",
  order = "desc",
  favoritesOnly = false
) {
  const { data } = await api.get<Product[]>("/products", {
    params: { sort_by: sortBy, order, favorites_only: favoritesOnly },
  });
  return data;
}

export async function getProduct(id: number) {
  const { data } = await api.get<ProductDetail>(`/products/${id}`);
  return data;
}

export async function getProductHistory(id: number) {
  const { data } = await api.get<{ product_id: number; history: PriceHistory[] }>(
    `/products/${id}/history`
  );
  return data;
}

export async function rescrapeProduct(id: number) {
  const { data } = await api.post(`/products/${id}/rescrape`);
  return data;
}

export async function toggleFavorite(id: number) {
  const { data } = await api.post<{ product_id: number; is_favorite: boolean }>(
    `/products/${id}/favorite`
  );
  return data;
}

export function getExportUrl(id: number) {
  return `${API_URL}/products/${id}/export`;
}

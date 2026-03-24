"use client";

import { useState, FormEvent } from "react";
import SearchBar from "@/components/SearchBar";
import ProductCard from "@/components/ProductCard";
import { searchProducts, saveProduct, scrapeByUrl, SearchResult } from "@/lib/api";

export default function Home() {
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searched, setSearched] = useState(false);
  const [isFallback, setIsFallback] = useState(false);
  const [trackingIds, setTrackingIds] = useState<Set<string>>(new Set());
  const [savedMessage, setSavedMessage] = useState<string | null>(null);

  // Scrape-by-URL state
  const [productUrl, setProductUrl] = useState("");
  const [scrapingUrl, setScrapingUrl] = useState(false);

  const handleSearch = async (query: string) => {
    setLoading(true);
    setError(null);
    setSavedMessage(null);
    setIsFallback(false);
    setSearched(true);
    try {
      const data = await searchProducts(query);
      setResults(data.results || []);
      setIsFallback(data.is_fallback || false);
      if (data.results.length === 0) {
        setError(data.message || "No results found.");
      }
    } catch (err) {
      console.error(err);
      setError("Failed to search. Make sure the backend is running.");
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  const handleTrack = async (product: SearchResult) => {
    const key = product.asin || product.url;
    setTrackingIds((prev) => new Set(prev).add(key));
    try {
      await saveProduct(product);
      setSavedMessage(`"${product.title.slice(0, 50)}..." is now being tracked!`);
      setTimeout(() => setSavedMessage(null), 3000);
    } catch (err) {
      console.error(err);
      setError("Failed to save product.");
    } finally {
      setTrackingIds((prev) => {
        const next = new Set(prev);
        next.delete(key);
        return next;
      });
    }
  };

  const handleScrapeUrl = async (e: FormEvent) => {
    e.preventDefault();
    const trimmed = productUrl.trim();
    if (!trimmed) return;
    setScrapingUrl(true);
    setError(null);
    setSavedMessage(null);
    try {
      const data = await scrapeByUrl(trimmed);
      setSavedMessage(
        `"${data.product?.title?.slice(0, 50) || "Product"}..." scraped and saved!`
      );
      setProductUrl("");
      setTimeout(() => setSavedMessage(null), 4000);
    } catch (err: unknown) {
      const msg =
        err instanceof Error ? err.message : "Failed to scrape URL.";
      setError(msg);
    } finally {
      setScrapingUrl(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <div className="text-center mb-8">
        <h1 className="text-3xl font-bold mb-2">Amazon Price Tracker</h1>
        <p className="text-muted text-sm">
          Search for products, track prices, and view trends over time.
        </p>
      </div>

      <SearchBar onSearch={handleSearch} loading={loading} />

      {/* Scrape by URL */}
      <div className="mt-4 max-w-2xl mx-auto">
        <details className="group">
          <summary className="text-sm text-muted cursor-pointer hover:text-foreground transition-colors">
            Or paste an Amazon product URL directly
          </summary>
          <form onSubmit={handleScrapeUrl} className="flex gap-2 mt-3">
            <input
              type="text"
              value={productUrl}
              onChange={(e) => setProductUrl(e.target.value)}
              placeholder="https://www.amazon.com/dp/..."
              className="flex-1 px-4 py-2 border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-primary/30 focus:border-primary bg-white"
            />
            <button
              type="submit"
              disabled={scrapingUrl || !productUrl.trim()}
              className="px-5 py-2 bg-primary text-white rounded-lg hover:bg-primary-hover text-sm font-medium disabled:opacity-50 transition-colors"
            >
              {scrapingUrl ? "Scraping..." : "Scrape URL"}
            </button>
          </form>
        </details>
      </div>

      {savedMessage && (
        <div className="mt-4 max-w-2xl mx-auto p-3 bg-green-50 border border-green-200 rounded-lg text-green-800 text-sm text-center">
          {savedMessage}
        </div>
      )}

      {error && (
        <div className="mt-4 max-w-2xl mx-auto p-3 bg-red-50 border border-red-200 rounded-lg text-red-800 text-sm text-center">
          {error}
        </div>
      )}

      {isFallback && (
        <div className="mt-4 max-w-2xl mx-auto p-3 bg-amber-50 border border-amber-200 rounded-lg text-amber-800 text-sm text-center">
          Amazon may be blocking automated requests. Showing sample products below.
          You can still track them or paste a direct product URL above.
        </div>
      )}

      {loading && (
        <div className="flex justify-center mt-12">
          <div className="flex flex-col items-center gap-3">
            <svg className="animate-spin h-8 w-8 text-primary" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            <p className="text-muted text-sm">Searching Amazon...</p>
          </div>
        </div>
      )}

      {!loading && searched && results.length > 0 && (
        <div className="mt-8">
          <p className="text-sm text-muted mb-4">{results.length} results found</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {results.map((product, i) => (
              <ProductCard
                key={product.asin || i}
                title={product.title}
                url={product.url}
                image_url={product.image_url}
                rating={product.rating}
                review_count={product.review_count}
                price={product.price}
                showTrackButton
                onTrack={() => handleTrack(product)}
                tracking={trackingIds.has(product.asin || product.url)}
              />
            ))}
          </div>
        </div>
      )}

      {!loading && searched && results.length === 0 && !error && (
        <div className="mt-12 text-center text-muted">
          <p className="text-lg">No products found</p>
          <p className="text-sm mt-1">Try a different search term.</p>
        </div>
      )}

      {!searched && (
        <div className="mt-16 text-center text-muted">
          <svg className="w-16 h-16 mx-auto mb-4 opacity-30" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
          </svg>
          <p>Search for an Amazon product to get started.</p>
        </div>
      )}
    </div>
  );
}

"use client";

import { useState, useEffect, use } from "react";
import Link from "next/link";
import Image from "next/image";
import PriceChart from "@/components/PriceChart";
import {
  getProduct,
  rescrapeProduct,
  toggleFavorite,
  getExportUrl,
  ProductDetail,
} from "@/lib/api";

export default function ProductDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = use(params);
  const productId = parseInt(id, 10);

  const [product, setProduct] = useState<ProductDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [rescraping, setRescraping] = useState(false);

  const fetchProduct = async () => {
    try {
      const data = await getProduct(productId);
      setProduct(data);
    } catch (err) {
      console.error(err);
      setError("Failed to load product.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProduct();
  }, [productId]);

  const handleRescrape = async () => {
    setRescraping(true);
    try {
      await rescrapeProduct(productId);
      await fetchProduct();
    } catch (err) {
      console.error(err);
      setError("Failed to re-scrape product.");
    } finally {
      setRescraping(false);
    }
  };

  const handleFavorite = async () => {
    try {
      const result = await toggleFavorite(productId);
      setProduct((prev) =>
        prev ? { ...prev, is_favorite: result.is_favorite } : prev
      );
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) {
    return (
      <div className="flex justify-center py-20">
        <svg className="animate-spin h-8 w-8 text-primary" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-8">
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg text-red-800">
          {error || "Product not found"}
        </div>
        <Link href="/products" className="mt-4 inline-block text-primary text-sm hover:underline">
          &larr; Back to products
        </Link>
      </div>
    );
  }

  const priceHistory = product.price_history || [];
  const prices = priceHistory.map((h) => h.price);
  const minPrice = prices.length > 0 ? Math.min(...prices) : null;
  const maxPrice = prices.length > 0 ? Math.max(...prices) : null;
  const avgPrice =
    prices.length > 0
      ? prices.reduce((a, b) => a + b, 0) / prices.length
      : null;

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <Link
        href="/products"
        className="text-primary text-sm hover:underline inline-flex items-center gap-1 mb-6"
      >
        &larr; Back to products
      </Link>

      <div className="bg-white rounded-lg border border-border p-6">
        {/* Product header */}
        <div className="flex flex-col md:flex-row gap-6">
          <div className="w-full md:w-64 h-64 relative flex-shrink-0 bg-gray-50 rounded-lg overflow-hidden">
            {product.image_url ? (
              <Image
                src={product.image_url}
                alt={product.title}
                fill
                className="object-contain p-4"
                unoptimized
              />
            ) : (
              <div className="flex items-center justify-center h-full text-muted text-sm">
                No image
              </div>
            )}
          </div>

          <div className="flex-1 min-w-0">
            <h1 className="text-xl font-bold mb-2">{product.title}</h1>

            <div className="flex items-center gap-3 mb-4">
              {product.current_price != null && (
                <span className="text-2xl font-bold text-primary">
                  ${product.current_price.toFixed(2)}
                </span>
              )}
              {product.rating != null && (
                <span className="flex items-center gap-1 text-sm text-muted">
                  <span className="text-accent">&#9733;</span>
                  {product.rating.toFixed(1)}
                </span>
              )}
              {product.review_count != null && (
                <span className="text-sm text-muted">
                  ({product.review_count.toLocaleString()} reviews)
                </span>
              )}
            </div>

            {/* Price stats */}
            {prices.length > 1 && (
              <div className="grid grid-cols-3 gap-3 mb-4">
                <div className="bg-green-50 rounded-lg p-3 text-center">
                  <p className="text-xs text-green-600 font-medium">Lowest</p>
                  <p className="text-lg font-bold text-green-700">
                    ${minPrice!.toFixed(2)}
                  </p>
                </div>
                <div className="bg-blue-50 rounded-lg p-3 text-center">
                  <p className="text-xs text-blue-600 font-medium">Average</p>
                  <p className="text-lg font-bold text-blue-700">
                    ${avgPrice!.toFixed(2)}
                  </p>
                </div>
                <div className="bg-red-50 rounded-lg p-3 text-center">
                  <p className="text-xs text-red-600 font-medium">Highest</p>
                  <p className="text-lg font-bold text-red-700">
                    ${maxPrice!.toFixed(2)}
                  </p>
                </div>
              </div>
            )}

            {/* Actions */}
            <div className="flex flex-wrap gap-2">
              <button
                onClick={handleRescrape}
                disabled={rescraping}
                className="px-4 py-2 bg-primary text-white rounded-md hover:bg-primary-hover text-sm font-medium disabled:opacity-50 transition-colors"
              >
                {rescraping ? "Re-scraping..." : "Re-scrape Price"}
              </button>
              <button
                onClick={handleFavorite}
                className={`px-4 py-2 border rounded-md text-sm font-medium transition-colors ${
                  product.is_favorite
                    ? "bg-amber-50 border-amber-300 text-amber-700"
                    : "border-border text-muted hover:bg-gray-50"
                }`}
              >
                {product.is_favorite ? "★ Favorited" : "☆ Favorite"}
              </button>
              <a
                href={getExportUrl(productId)}
                className="px-4 py-2 border border-border rounded-md text-sm font-medium text-muted hover:bg-gray-50 transition-colors"
              >
                Export CSV
              </a>
              <a
                href={product.url}
                target="_blank"
                rel="noopener noreferrer"
                className="px-4 py-2 border border-border rounded-md text-sm font-medium text-muted hover:bg-gray-50 transition-colors"
              >
                View on Amazon ↗
              </a>
            </div>
          </div>
        </div>

        {/* Price Chart */}
        <div className="mt-8">
          <h2 className="text-lg font-semibold mb-4">Price History</h2>
          <PriceChart data={priceHistory} />
        </div>

        {/* Price history table */}
        {priceHistory.length > 0 && (
          <div className="mt-8">
            <h2 className="text-lg font-semibold mb-4">Price Log</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border">
                    <th className="text-left py-2 px-3 font-medium text-muted">Date</th>
                    <th className="text-right py-2 px-3 font-medium text-muted">Price</th>
                    <th className="text-right py-2 px-3 font-medium text-muted">Change</th>
                  </tr>
                </thead>
                <tbody>
                  {[...priceHistory].reverse().map((entry, i, arr) => {
                    const prev = arr[i + 1];
                    const change = prev ? entry.price - prev.price : 0;
                    return (
                      <tr key={entry.id} className="border-b border-border/50">
                        <td className="py-2 px-3">
                          {new Date(entry.scraped_at).toLocaleString()}
                        </td>
                        <td className="py-2 px-3 text-right font-medium">
                          ${entry.price.toFixed(2)}
                        </td>
                        <td className={`py-2 px-3 text-right ${
                          change > 0 ? "text-red-600" : change < 0 ? "text-green-600" : "text-muted"
                        }`}>
                          {change !== 0 && (
                            <>
                              {change > 0 ? "+" : ""}${change.toFixed(2)}
                            </>
                          )}
                          {change === 0 && "—"}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

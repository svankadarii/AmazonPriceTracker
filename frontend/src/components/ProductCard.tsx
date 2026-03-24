"use client";

import Image from "next/image";
import Link from "next/link";

interface ProductCardProps {
  id?: number;
  title: string;
  url: string;
  image_url: string | null;
  rating: number | null;
  review_count: number | null;
  price: number | null;
  is_favorite?: boolean;
  showTrackButton?: boolean;
  onTrack?: () => void;
  tracking?: boolean;
}

export default function ProductCard({
  id,
  title,
  image_url,
  rating,
  review_count,
  price,
  is_favorite,
  showTrackButton,
  onTrack,
  tracking,
}: ProductCardProps) {
  const card = (
    <div className="bg-white rounded-lg border border-border hover:shadow-lg transition-shadow p-4 flex flex-col h-full">
      <div className="relative w-full h-48 mb-3 flex items-center justify-center bg-gray-50 rounded overflow-hidden">
        {image_url ? (
          <Image
            src={image_url}
            alt={title}
            fill
            className="object-contain p-2"
            sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 25vw"
            unoptimized
          />
        ) : (
          <div className="text-muted text-sm">No image</div>
        )}
        {is_favorite && (
          <span className="absolute top-2 right-2 text-accent text-lg">&#9733;</span>
        )}
      </div>

      <h3 className="font-medium text-sm line-clamp-2 mb-2 flex-grow" title={title}>
        {title}
      </h3>

      <div className="mt-auto space-y-2">
        {price != null ? (
          <p className="text-xl font-bold text-foreground">${price.toFixed(2)}</p>
        ) : (
          <p className="text-sm text-muted">Price unavailable</p>
        )}

        <div className="flex items-center gap-2 text-sm text-muted">
          {rating != null && (
            <span className="flex items-center gap-1">
              <span className="text-accent">&#9733;</span>
              {rating.toFixed(1)}
            </span>
          )}
          {review_count != null && (
            <span>({review_count.toLocaleString()} reviews)</span>
          )}
        </div>

        {showTrackButton && onTrack && (
          <button
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onTrack();
            }}
            disabled={tracking}
            className="w-full mt-2 px-4 py-2 bg-primary text-white rounded-md hover:bg-primary-hover transition-colors text-sm font-medium disabled:opacity-50"
          >
            {tracking ? "Saving..." : "Track This Product"}
          </button>
        )}
      </div>
    </div>
  );

  if (id != null && !showTrackButton) {
    return <Link href={`/products/${id}`}>{card}</Link>;
  }
  return card;
}

from datetime import datetime
from app.db.database import get_db
from app.models.schemas import ProductCreate


def upsert_product(product: ProductCreate) -> int:
    """Insert or update a product. Returns the product id."""
    with get_db() as conn:
        # Try to find existing product by ASIN or URL
        existing = None
        if product.asin:
            existing = conn.execute(
                "SELECT id FROM products WHERE asin = ?", (product.asin,)
            ).fetchone()
        if not existing:
            existing = conn.execute(
                "SELECT id FROM products WHERE url = ?", (product.url,)
            ).fetchone()

        now = datetime.utcnow().isoformat()

        if existing:
            product_id = existing["id"]
            conn.execute(
                """UPDATE products
                   SET title = ?, image_url = ?, rating = ?, review_count = ?, updated_at = ?
                   WHERE id = ?""",
                (product.title, product.image_url, product.rating,
                 product.review_count, now, product_id),
            )
        else:
            cursor = conn.execute(
                """INSERT INTO products (title, url, image_url, rating, review_count, asin, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (product.title, product.url, product.image_url, product.rating,
                 product.review_count, product.asin, now, now),
            )
            product_id = cursor.lastrowid

        # Record price history if price is available
        if product.price is not None:
            conn.execute(
                "INSERT INTO price_history (product_id, price, scraped_at) VALUES (?, ?, ?)",
                (product_id, product.price, now),
            )

        return product_id


def get_all_products(sort_by: str = "updated_at", order: str = "desc",
                     favorites_only: bool = False) -> list[dict]:
    with get_db() as conn:
        allowed_sorts = {"title", "updated_at", "created_at", "rating", "review_count"}
        if sort_by not in allowed_sorts:
            sort_by = "updated_at"
        order_dir = "ASC" if order.lower() == "asc" else "DESC"

        query = """
            SELECT p.*,
                   (SELECT ph.price FROM price_history ph
                    WHERE ph.product_id = p.id
                    ORDER BY ph.scraped_at DESC LIMIT 1) as current_price
            FROM products p
        """
        if favorites_only:
            query += " WHERE p.is_favorite = 1"
        query += f" ORDER BY p.{sort_by} {order_dir}"

        rows = conn.execute(query).fetchall()
        return [dict(r) for r in rows]


def get_product_by_id(product_id: int) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            """SELECT p.*,
                      (SELECT ph.price FROM price_history ph
                       WHERE ph.product_id = p.id
                       ORDER BY ph.scraped_at DESC LIMIT 1) as current_price
               FROM products p WHERE p.id = ?""",
            (product_id,),
        ).fetchone()
        return dict(row) if row else None


def get_price_history(product_id: int) -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            "SELECT * FROM price_history WHERE product_id = ? ORDER BY scraped_at ASC",
            (product_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def toggle_favorite(product_id: int) -> bool:
    with get_db() as conn:
        row = conn.execute("SELECT is_favorite FROM products WHERE id = ?", (product_id,)).fetchone()
        if not row:
            return False
        new_val = 0 if row["is_favorite"] else 1
        conn.execute("UPDATE products SET is_favorite = ? WHERE id = ?", (new_val, product_id))
        return bool(new_val)


def get_all_tracked_product_urls() -> list[dict]:
    """Get all products for re-scraping."""
    with get_db() as conn:
        rows = conn.execute("SELECT id, url, asin FROM products").fetchall()
        return [dict(r) for r in rows]


def export_price_history_csv(product_id: int) -> list[dict]:
    with get_db() as conn:
        rows = conn.execute(
            """SELECT p.title, p.url, ph.price, ph.scraped_at
               FROM price_history ph
               JOIN products p ON p.id = ph.product_id
               WHERE ph.product_id = ?
               ORDER BY ph.scraped_at ASC""",
            (product_id,),
        ).fetchall()
        return [dict(r) for r in rows]

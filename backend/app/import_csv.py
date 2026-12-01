"""Import a REAL product dataset (CSV / CSV.GZ) with image URLs.

    python -m app.import_csv products.csv
    python -m app.import_csv amazon.csv --map-to-default      # fold any categories into the 12 built-in ones
    python -m app.import_csv big.csv.gz --limit 2000000 --replace

Column names are auto-detected (case-insensitive). Recognised aliases:
  name:  name, title, product_name, product title
  price: discounted_price, selling_price, sale_price, price      mrp: actual_price, mrp, retail_price, list_price
  category: category, main_category, product_category_tree      (trees like "A|B|C" or "A > B > C" are split)
  brand, rating (rating_value), reviews (rating_count), description (about_product), tags,
  image: img_link, image_url, image, images  (first http(s) URL found is used)
Prices like "₹1,099" or "Rs. 499.00" are cleaned automatically.
"""
import argparse
import csv
import gzip
import re
import sys
import time

from sqlalchemy import text

from . import models  # noqa: F401
from . import search
from .database import Base, engine
from .generator import popularity_score
from .seed import bulk_begin, bulk_finish
from .chatbot import CATEGORIES

ALIASES = {
    "name": ["name", "title", "product_name", "product name", "product title", "product_title"],
    "price": ["discounted_price", "selling_price", "sale_price", "discounted price", "price", "retail_price"],
    "mrp": ["actual_price", "mrp", "list_price", "original_price", "retail_price"],
    "category": ["category", "main_category", "product_category_tree", "product_category", "categories"],
    "brand": ["brand", "manufacturer", "brand_name"],
    "rating": ["rating", "product_rating", "average_rating", "overall_rating", "rating_value"],
    "reviews": ["rating_count", "reviews", "review_count", "number_of_reviews", "reviews_count"],
    "description": ["about_product", "description", "product_description", "about"],
    "tags": ["tags", "keywords"],
    "image": ["img_link", "image_url", "image", "images", "image_link", "imgurl", "image_urls", "product_image"],
}
URL_RE = re.compile(r"https?://[^\s,|\"'\[\]]+")
NUM_RE = re.compile(r"[\d,]*\.?\d+")


def num(v, default=0.0):
    m = NUM_RE.search(str(v or "").replace("₹", "").replace(",", ""))
    try:
        return float(m.group(0).replace(",", "")) if m else default
    except ValueError:
        return default


def pick(headers, key):
    low = {h.lower().strip(): h for h in headers}
    for a in ALIASES[key]:
        if a in low:
            return low[a]
    return None


def split_category(raw):
    parts = [p.strip() for p in re.split(r"\s*(?:\||>|/|&gt;)\s*", str(raw or "")) if p.strip()]
    parts = [p.strip("[]\"' ") for p in parts]
    return (parts[0] if parts else "general"), (parts[-1] if len(parts) > 1 else "")


def map_default(text_blob):
    t = text_blob.lower()
    for cat, kws in CATEGORIES.items():
        if cat in t or any(k in t for k in kws):
            return cat
    return "other"


def rows_from_csv(path, limit, map_to_default):
    opener = gzip.open if path.endswith(".gz") else open
    csv.field_size_limit(min(sys.maxsize, 2**31 - 1))
    with opener(path, "rt", encoding="utf-8", errors="replace", newline="") as f:
        rd = csv.DictReader(f)
        cols = {k: pick(rd.fieldnames or [], k) for k in ALIASES}
        if not cols["name"] or not (cols["price"] or cols["mrp"]):
            sys.exit(f"Could not find name/price columns. Headers seen: {rd.fieldnames}")
        print("  column mapping:", {k: v for k, v in cols.items() if v})
        n = 0
        for r in rd:
            g = lambda k: (r.get(cols[k]) or "").strip() if cols[k] else ""
            name = g("name")[:240]
            price, mrp = num(g("price")), num(g("mrp"))
            price = price or mrp
            if not name or price <= 0:
                continue
            mrp = max(mrp, price)
            cat, sub = split_category(g("category"))
            if map_to_default:
                cat = map_default(f"{g('category')} {name}")
            rating, reviews = min(num(g("rating")), 5.0), int(num(g("reviews")))
            m = URL_RE.search(g("image"))
            desc = g("description")[:1500]
            yield (name, cat.lower()[:60], sub[:90], g("brand")[:90], price, mrp, rating, reviews,
                   popularity_score(rating, reviews), desc, (g("tags") or f"{cat} {sub}".lower())[:300],
                   m.group(0) if m else "", 50)
            n += 1
            if limit and n >= limit:
                break


SQL = ("INSERT INTO products (name, category, subcategory, brand, price, mrp, rating, reviews, popularity, "
       "description, tags, image, stock) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)")


def main():
    ap = argparse.ArgumentParser(description="Import a product CSV into SmartShop AI")
    ap.add_argument("path")
    ap.add_argument("--limit", type=int, default=0, help="max rows (0 = all)")
    ap.add_argument("--replace", action="store_true", help="delete the existing catalog first")
    ap.add_argument("--map-to-default", action="store_true", help="map categories to the 12 built-in ones by keywords")
    a = ap.parse_args()
    Base.metadata.create_all(bind=engine)
    t0 = time.time()
    if a.replace:
        with engine.begin() as c:
            search.drop_triggers(c)
            c.execute(text("DROP TABLE IF EXISTS products_fts"))
            c.execute(text("DELETE FROM order_items")); c.execute(text("DELETE FROM events")); c.execute(text("DELETE FROM products"))
        search.reset_fts_state()
    bulk_begin(engine)
    raw = engine.raw_connection()
    total = 0
    try:
        con = raw.driver_connection
        con.execute("PRAGMA synchronous=OFF")
        batch = []
        for row in rows_from_csv(a.path, a.limit, a.map_to_default):
            batch.append(row)
            if len(batch) >= 20_000:
                con.executemany(SQL, batch); con.commit(); total += len(batch); batch = []
                print(f"\r  imported {total:,}", end="", flush=True)
        if batch:
            con.executemany(SQL, batch); con.commit(); total += len(batch)
    finally:
        raw.close()
    print(f"\r  imported {total:,} products")
    bulk_finish(engine)
    search.facet_counts.clear()
    print(f"Done in {time.time() - t0:.0f}s. Restart the API so cached category counts refresh.")


if __name__ == "__main__":
    main()

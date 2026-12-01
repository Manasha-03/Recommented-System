"""Synthetic catalog generator - millions of products with image URLs.

    python -m app.seed --count 1000000

* deterministic (same --seed => same catalog)
* inserts in 50k-row batches with indexes/FTS deferred until the end
* every product gets a stable image URL built from IMAGE_URL_TEMPLATE
"""
import math
import os
import random
import sys
import time
import zlib

from .taxonomy import (ALL_TYPES, BRANDS, BOOK_SUBJECTS, BOOK_TEMPLATES, CATEGORY_VARIANTS, CATEGORY_WEIGHT,
                       COLORS, FEATURES, SERIES, TYPE_FEATURES, TYPE_VARIANTS, USES, NOVEL_ADJ, NOVEL_NOUN, KID_ANIMAL,
                       KID_THING, BIO_FIRST, BIO_LAST)

# Placeholders: {id} {keyword} {category} {subcategory}
# loremflickr serves a keyword-matched photo and `lock` keeps it stable per product.
DEFAULT_IMAGE_TEMPLATE = "https://loremflickr.com/400/400/{keyword}?lock={id}"

INSERT_SQL = ("INSERT INTO products (id, name, category, subcategory, brand, price, mrp, rating, reviews, "
              "popularity, description, tags, image, stock) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)")


def popularity_score(rating: float, reviews: int, m: int = 50, prior: float = 4.0) -> float:
    """Bayesian-average rating x log(review volume): a product with 5.0 from 2 reviews
    must not outrank one with 4.6 from 20,000 reviews."""
    reviews = max(0, int(reviews or 0))
    bayes = (reviews * float(rating or 0) + m * prior) / (reviews + m)
    return round(bayes * math.log10(10 + reviews), 3)


def nice_price(x: float) -> float:
    if x < 100:
        return float(max(1, round(x)))
    if x < 1000:
        return float(max(1, round(x / 10) * 10 - 1))
    return float(round(x / 100) * 100 - 1)


def _book_title(rng, sub, n):
    if sub in BOOK_TEMPLATES:
        s = rng.choice(BOOK_SUBJECTS[sub])
        return rng.choice(BOOK_TEMPLATES[sub]).format(s=s, n=rng.randint(1, 12)), s.lower()
    if sub == "Fiction Novel":
        a, b = rng.choice(NOVEL_ADJ), rng.choice(NOVEL_NOUN)
        return rng.choice([f"The {a} {b}", f"{a} {b}", f"The {b} of {rng.choice(NOVEL_NOUN)}s"]), f"{a} {b}".lower()
    if sub == "Children's Storybook":
        return f"Little {rng.choice(KID_ANIMAL)} and the {rng.choice(KID_THING)}", "animals adventure"
    if sub == "Biography":
        return rng.choice([f"{rng.choice(BIO_FIRST)} {rng.choice(BIO_LAST)}: A Life in Full",
                           f"Becoming {rng.choice(BIO_FIRST)} {rng.choice(BIO_LAST)}"]), "life story"
    return None, ""


def generate_rows(count, start_id, rng, image_template, log_every=None):
    """Yield product tuples."""
    types = ALL_TYPES
    n_by_cat = {}
    for t in types:
        n_by_cat[t[0]] = n_by_cat.get(t[0], 0) + 1
    weights = [CATEGORY_WEIGHT[t[0]] / n_by_cat[t[0]] for t in types]
    brand_tier = {b: 0.85 + (zlib.crc32(b.encode()) % 41) / 100 for bl in BRANDS.values() for b in bl}
    letters = "ABCDEFGHJKLMNPRSTVXZ"
    rnd, choice, rint = rng.random, rng.choice, rng.randint

    CH = 50_000
    done = 0
    while done < count:
        k = min(CH, count - done)
        picks = rng.choices(types, weights=weights, k=k)
        rows = []
        for j in range(k):
            pid = start_id + done + j
            cat, sub, lo, hi, kw, tags, _ = picks[j]
            brands = BRANDS[cat]
            brand = choice(brands)

            # --- variant (colour / size / spec) ---
            pool = TYPE_VARIANTS.get(sub) or CATEGORY_VARIANTS.get(cat)
            if pool:
                variant = choice(pool)
                if cat == "fashion" and sub not in TYPE_VARIANTS:
                    variant = f"{choice(COLORS)}, {variant}"
            else:
                variant = choice(COLORS)

            # --- name / extra tags ---
            title, extra_tags = (None, "")
            if cat == "books":
                title, extra_tags = _book_title(rng, sub, pid)
            if title:
                name = f"{title} ({variant})"
                desc_head = f'"{title}" - {variant.lower()} edition published by {brand}.'
            else:
                name = f"{brand} {choice(SERIES)} {choice(letters)}{rint(100, 999)} {sub} ({variant})"
                desc_head = f"{brand} {sub.lower()}."

            # --- price: log-uniform inside the type's band, skewed to cheaper items, brand tier applied ---
            raw = lo * (hi / lo) ** (rnd() ** 1.7) * brand_tier[brand]
            price = nice_price(min(max(raw, lo), hi * 1.1))
            disc = 0.0 if rnd() < 0.15 else rnd() * 0.45
            mrp = nice_price(price / (1 - disc)) if disc > 0.02 else price
            if mrp < price:
                mrp = price

            # --- social proof ---
            rating = round(min(5.0, max(1.9, 1 + 4 * rng.betavariate(7, 1.8))), 1)
            reviews = min(int(rng.paretovariate(1.1) * 4), 250_000)
            pop = popularity_score(rating, reviews)

            feats = TYPE_FEATURES.get(sub) or FEATURES[cat]
            a = rng.randrange(len(feats))
            b = (a + 1 + rng.randrange(len(feats) - 1)) % len(feats)
            desc = f"{desc_head} {feats[a]}. {feats[b]}. {choice(USES)}"
            stock = 0 if rnd() < 0.03 else rint(5, 500)
            image = image_template.format(id=pid, keyword=kw.replace('-', ','), category=cat, subcategory=sub)
            rows.append((pid, name, cat, sub, brand, price, mrp, rating, reviews, pop, desc,
                         f"{tags} {extra_tags}".strip(), image, stock))
        done += k
        yield rows


def bulk_insert_products(engine, count, image_template=None, seed=42, log=print):
    """Fast SQLite bulk insert. Returns number of rows inserted."""
    if engine.dialect.name != "sqlite":
        sys.exit("Bulk seeding is implemented for SQLite. For PostgreSQL/MySQL, generate with SQLite "
                 "and export, or load real data with app.import_csv.")
    image_template = image_template or os.getenv("IMAGE_URL_TEMPLATE") or DEFAULT_IMAGE_TEMPLATE
    rng = random.Random(seed)
    raw = engine.raw_connection()
    try:
        con = raw.driver_connection
        con.execute("PRAGMA synchronous=OFF")
        start_id = (con.execute("SELECT COALESCE(MAX(id),0) FROM products").fetchone()[0]) + 1
        t0, inserted = time.time(), 0
        con.execute("BEGIN")
        for rows in generate_rows(count, start_id, rng, image_template):
            con.executemany(INSERT_SQL, rows)
            inserted += len(rows)
            el = time.time() - t0
            rate = inserted / el if el else 0
            eta = (count - inserted) / rate if rate else 0
            log(f"\r  products: {inserted:>10,}/{count:,}  {rate:>8,.0f} rows/s  ETA {eta:5.0f}s", end="")
        con.execute("COMMIT")
        log("")
        con.execute("PRAGMA synchronous=NORMAL")
        return inserted
    finally:
        raw.close()

"""Scalable product search.

* SQLite: FTS5 full-text index (prefix + stemming + BM25) and covering b-tree indexes.
* Other databases: falls back to simple LIKE matching (see README for PostgreSQL notes).
* Everything is paginated (limit/offset, `has_more` instead of expensive COUNT(*)).
"""
import re
import time
from functools import wraps

from sqlalchemy import text

PRODUCT_COLS = ("p.id, p.name, p.category, p.subcategory, p.brand, p.price, p.mrp, p.rating, "
                "p.reviews, p.description, p.tags, p.image, p.stock")
FTS_COLS = "name, brand, subcategory, tags, category"
MAX_OFFSET = 10_000
MAX_LIMIT = 60

INDEX_SQL = [
    "CREATE INDEX IF NOT EXISTS ix_products_cat_sub ON products(category, subcategory)",
    "CREATE INDEX IF NOT EXISTS ix_products_cat_pop ON products(category, popularity DESC)",
    "CREATE INDEX IF NOT EXISTS ix_products_sub_pop ON products(subcategory, popularity DESC)",
    "CREATE INDEX IF NOT EXISTS ix_products_cat_price ON products(category, price)",
    "CREATE INDEX IF NOT EXISTS ix_products_cat_rating ON products(category, rating DESC)",
    "CREATE INDEX IF NOT EXISTS ix_products_pop ON products(popularity DESC)",
    "CREATE INDEX IF NOT EXISTS ix_products_price ON products(price)",
    "CREATE INDEX IF NOT EXISTS ix_products_rating ON products(rating DESC, reviews DESC)",
    "CREATE INDEX IF NOT EXISTS ix_events_user ON events(user_id, created_at)",
    "CREATE INDEX IF NOT EXISTS ix_events_product ON events(product_id)",
    "CREATE INDEX IF NOT EXISTS ix_orders_user ON orders(user_id)",
]

TRIGGER_SQL = {
    "products_ai": f"""CREATE TRIGGER IF NOT EXISTS products_ai AFTER INSERT ON products BEGIN
        INSERT INTO products_fts(rowid, {FTS_COLS}) VALUES (new.id, new.name, new.brand, new.subcategory, new.tags, new.category);
    END""",
    "products_ad": f"""CREATE TRIGGER IF NOT EXISTS products_ad AFTER DELETE ON products BEGIN
        INSERT INTO products_fts(products_fts, rowid, {FTS_COLS}) VALUES ('delete', old.id, old.name, old.brand, old.subcategory, old.tags, old.category);
    END""",
    "products_au": f"""CREATE TRIGGER IF NOT EXISTS products_au AFTER UPDATE OF name, brand, subcategory, tags, category ON products BEGIN
        INSERT INTO products_fts(products_fts, rowid, {FTS_COLS}) VALUES ('delete', old.id, old.name, old.brand, old.subcategory, old.tags, old.category);
        INSERT INTO products_fts(rowid, {FTS_COLS}) VALUES (new.id, new.name, new.brand, new.subcategory, new.tags, new.category);
    END""",
}


# ----------------------------------------------------------------- tiny TTL cache
def ttl_cache(seconds):
    def deco(fn):
        store = {}

        @wraps(fn)
        def wrapper(*args, **kwargs):
            key = (args[1:] if args and hasattr(args[0], "execute") else args, tuple(sorted(kwargs.items())))
            hit = store.get(key)
            now = time.time()
            if hit and now - hit[0] < seconds:
                return hit[1]
            value = fn(*args, **kwargs)
            store[key] = (now, value)
            return value
        wrapper.clear = store.clear
        return wrapper
    return deco


# ----------------------------------------------------------------- schema helpers
def is_sqlite(db) -> bool:
    return db.get_bind().dialect.name == "sqlite"


def fts_supported(conn) -> bool:
    try:
        conn.execute(text("CREATE VIRTUAL TABLE temp._fts5_probe USING fts5(x)"))
        conn.execute(text("DROP TABLE temp._fts5_probe"))
        return True
    except Exception:
        return False


_FTS_STATE = {}


def has_fts(db) -> bool:
    """True when the FTS5 table exists (cached per process)."""
    if "ok" not in _FTS_STATE:
        if not is_sqlite(db):
            _FTS_STATE["ok"] = False
        else:
            row = db.execute(text("SELECT 1 FROM sqlite_master WHERE type='table' AND name='products_fts'")).first()
            _FTS_STATE["ok"] = bool(row)
    return _FTS_STATE["ok"]


def reset_fts_state():
    _FTS_STATE.clear()


def ensure_indexes(conn):
    """Create b-tree indexes (idempotent). `conn` is a SQLAlchemy Connection."""
    for sql in INDEX_SQL:
        conn.execute(text(sql))


def create_fts(conn, rebuild: bool = True, log=print):
    """Create the FTS5 index over name/brand/subcategory/tags/category (external-content table)."""
    conn.execute(text(
        f"CREATE VIRTUAL TABLE IF NOT EXISTS products_fts USING fts5({FTS_COLS}, "
        "content='products', content_rowid='id', tokenize='porter unicode61 remove_diacritics 2', prefix='2 3')"))
    if rebuild:
        log("  building full-text index (this is the slowest step for millions of rows)...")
        conn.execute(text("INSERT INTO products_fts(products_fts) VALUES('rebuild')"))
    reset_fts_state()


def drop_triggers(conn):
    for name in TRIGGER_SQL:
        conn.execute(text(f"DROP TRIGGER IF EXISTS {name}"))


def create_triggers(conn):
    for sql in TRIGGER_SQL.values():
        conn.execute(text(sql))


def ensure_search_ready(engine, log=print):
    """Called on API start-up. Cheap when everything already exists."""
    if engine.dialect.name != "sqlite":
        return
    with engine.begin() as conn:
        ensure_indexes(conn)
        have = conn.execute(text("SELECT 1 FROM sqlite_master WHERE name='products_fts'")).first()
        if not have and fts_supported(conn):
            n = conn.execute(text("SELECT COUNT(*) FROM products")).scalar() or 0
            if n:
                log(f"[search] FTS index missing - building it for {n:,} products...")
            create_fts(conn, rebuild=bool(n), log=log)
            create_triggers(conn)


# ----------------------------------------------------------------- query building
def tokens(q: str):
    return re.findall(r"[a-z0-9]+", (q or "").lower())[:8]


def build_match(words, mode="and"):
    """FTS5 MATCH expression with prefix matching: wireless mou -> "wireless"* AND "mou"*"""
    parts = [f'"{w}"*' if len(w) > 1 else f'"{w}"' for w in words]
    return (" AND " if mode == "and" else " OR ").join(parts)


ORDERS = {
    "price_asc": "p.price ASC, p.id",
    "price_desc": "p.price DESC, p.id",
    "rating": "p.rating DESC, p.reviews DESC, p.id",
    "popular": "p.popularity DESC, p.id",
}


def _filters(category, subcategory, min_price, max_price, min_rating, in_stock):
    where, params = [], {}
    if category and category != "all":
        where.append("p.category = :category")
        params["category"] = category
    if subcategory:
        where.append("p.subcategory = :subcategory")
        params["subcategory"] = subcategory
    if min_price:
        where.append("p.price >= :min_price")
        params["min_price"] = min_price
    if max_price:
        where.append("p.price <= :max_price")
        params["max_price"] = max_price
    if min_rating:
        where.append("p.rating >= :min_rating")
        params["min_rating"] = min_rating
    if in_stock:
        where.append("p.stock > 0")
    return where, params


def search_products(db, q="", category="", subcategory="", min_price=0, max_price=0, min_rating=0,
                    sort="popular", limit=24, offset=0, in_stock=False, match_mode="and"):
    """Returns (rows: list[dict], has_more: bool)."""
    limit = max(1, min(int(limit), MAX_LIMIT))
    offset = max(0, min(int(offset), MAX_OFFSET))
    where, params = _filters(category, subcategory, min_price, max_price, min_rating, in_stock)
    words = tokens(q)
    params.update(lim=limit + 1, off=offset)

    if words and has_fts(db):
        params["m"] = build_match(words, match_mode)
        where.insert(0, "products_fts MATCH :m")
        if sort in ORDERS and sort != "popular":
            order = ORDERS[sort]
        else:  # relevance: BM25 (name/brand/subcategory weighted highest) nudged by popularity
            order = "bm25(products_fts, 10.0, 6.0, 8.0, 3.0, 1.0) - 0.05 * p.popularity, p.id"
        sql = (f"SELECT {PRODUCT_COLS} FROM products_fts JOIN products p ON p.id = products_fts.rowid "
               f"WHERE {' AND '.join(where)} ORDER BY {order} LIMIT :lim OFFSET :off")
    else:
        for i, w in enumerate(words):  # fallback: every word must appear somewhere
            params[f"w{i}"] = f"%{w}%"
            where.append(f"(p.name LIKE :w{i} OR p.tags LIKE :w{i} OR p.brand LIKE :w{i} "
                         f"OR p.category LIKE :w{i} OR p.subcategory LIKE :w{i})")
        order = ORDERS.get(sort, ORDERS["popular"])
        sql = (f"SELECT {PRODUCT_COLS} FROM products p "
               f"{'WHERE ' + ' AND '.join(where) if where else ''} ORDER BY {order} LIMIT :lim OFFSET :off")

    rows = [dict(r) for r in db.execute(text(sql), params).mappings().all()]
    has_more = len(rows) > limit
    return rows[:limit], has_more


def get_product(db, product_id):
    row = db.execute(text(f"SELECT {PRODUCT_COLS} FROM products p WHERE p.id = :i"), {"i": product_id}).mappings().first()
    return dict(row) if row else None


# ----------------------------------------------------------------- cached facets
@ttl_cache(600)
def facet_counts(db):
    """[(category, subcategory, count)] - one pass over a covering index, cached 10 minutes."""
    rows = db.execute(text("SELECT category, subcategory, COUNT(*) FROM products GROUP BY category, subcategory")).all()
    return [(r[0], r[1], r[2]) for r in rows]


def categories(db, limit=40):
    agg = {}
    for cat, _, n in facet_counts(db):
        agg[cat] = agg.get(cat, 0) + n
    out = [{"name": k, "count": v} for k, v in sorted(agg.items(), key=lambda kv: -kv[1])]
    return out[:limit]


def subcategories(db, category, limit=40):
    rows = [(s, n) for c, s, n in facet_counts(db) if c == category and s]
    return [{"name": s, "count": n} for s, n in sorted(rows, key=lambda x: -x[1])[:limit]]


@ttl_cache(300)
def stats(db):
    row = db.execute(text("SELECT COUNT(*) FROM products")).scalar() or 0
    users = db.execute(text("SELECT COUNT(*) FROM users")).scalar() or 0
    events = db.execute(text("SELECT COUNT(*) FROM events")).scalar() or 0
    return {"products": row, "users": users, "events": events, "fts": has_fts(db)}


def suggest(db, q, limit=8):
    """Instant search-as-you-type suggestions built from the cached taxonomy (no table scan)."""
    from .taxonomy import BRANDS
    words = tokens(q)
    if not words:
        return []
    brands = {b.lower(): b for bl in BRANDS.values() for b in bl if " " not in b}
    brand = None
    if len(words) > 1 and words[0] in brands:      # "nexora smart" -> brand + product type
        brand, words = brands[words[0]], words[1:]
    head, last = words[:-1], words[-1]
    out = []
    for sub in sorted({s for _, s, _ in facet_counts(db) if s}, key=str.lower):
        low = sub.lower()
        if all(h in low for h in head) and any(w.startswith(last) for w in re.findall(r"[a-z0-9]+", low)):
            out.append(f"{brand} {sub}" if brand else sub)
    if not brand and not head:                      # typing a brand name
        out += [b for lb, b in sorted(brands.items()) if lb.startswith(last)][:3]
    return out[:limit]
